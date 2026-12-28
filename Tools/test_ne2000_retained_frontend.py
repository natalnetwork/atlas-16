#!/usr/bin/env python3
"""Actual retained owner + hardware-loss monitor + three-clock NIC RTL."""
import test_ne2000_host_cdc_frontend as cdc

cdc.FILES=(*cdc.FILES,"atlas_ne2000_host_cdc_frontend","atlas_ne2000_supervisor","atlas_ne2000_supervised_frontend","atlas_ne2000_admin_cdc","atlas_ne2000_three_clock_frontend","atlas_ne2000_admin_owner","atlas_ne2000_hps_loss")
cdc.TOP="atlas_ne2000_retained_frontend"
cdc.TB="tb_ne2000_retained_frontend"
cdc.MUTANTS={
    "owner_wrong_clock": (".clk(a_clk),.rst(rst),.ingress_fence(ingress_fence)",".clk(h_clk),.rst(rst),.ingress_fence(ingress_fence)"),
    "owner_reset_on_fence": (".clk(a_clk),.rst(rst),.ingress_fence(ingress_fence)",".clk(a_clk),.rst(rst||ingress_fence),.ingress_fence(ingress_fence)"),
    "owner_ignores_fence": (".clk(a_clk),.rst(rst),.ingress_fence(ingress_fence)",".clk(a_clk),.rst(rst),.ingress_fence(1'b0)"),
    "ignore_raw_hps_reset": (".hps_reset_active(hps_reset_active)",".hps_reset_active(1'b0)"),
    "ignore_service_loss": (".service_loss(service_loss)",".service_loss(1'b0)"),
    "wrong_command_id": (".a_cmd_id(command[130:67])",".a_cmd_id(command[194:131])"),
    "wrong_argument": (".a_cmd_arg(command[66:3])",".a_cmd_arg(command[130:67])"),
    "wrong_reply_ticket": (".a_rsp_ticket(response[63:0])",".a_rsp_ticket()"),
    "fake_peer_proof": (".peer_reset_confirmed(peer_reset_confirmed)",".peer_reset_confirmed(1'b1)"),
}
# Reuse packet generation / test execution; structural check specific to
# wrapper is implemented separately because hierarchy names are prefixed.
if __name__=="__main__":
    import argparse, pathlib, tempfile, shutil, zlib, subprocess, json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iverilog-root",type=pathlib.Path)
    p.add_argument("--yosys")
    p.add_argument("--mutations",action="store_true")
    a=p.parse_args()
    if a.iverilog_root:
        root=a.iverilog_root.resolve();lib=root/"lib/x86_64-linux-gnu/ivl"
        cc=[str(root/"bin/iverilog"),"-B",str(lib)];vv=[str(root/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:p.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        path=pathlib.Path(d)
        before=bytes.fromhex("024154160001")+bytes((k*17+23)&255 for k in range(54))
        packet=bytes((1,0x47,64,0))+before+zlib.crc32(before).to_bytes(4,"little")
        (path/"packet.hex").write_text(packet.hex("\n")+"\n")
        source=cdc.HW/(cdc.TOP+".sv")
        cdc.run(cc,vv,source,path)
        if a.mutations:
            original=source.read_text()
            for name,(old,new) in cdc.MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mutant=path/(name+".sv");mutant.write_text(original.replace(old,new))
                print("Reject",name,flush=True);cdc.run(cc,vv,mutant,path,True)
            print(f"PASS {len(cdc.MUTANTS)} deliberate retained-owner binding defects rejected")
        if a.yosys:
            out=path/"shape.json"
            cmd="read_verilog -sv "+" ".join(f'"{q.resolve()}"' for q in (source,*[cdc.HW/(x+".sv") for x in cdc.FILES]))
            cmd+=f'; hierarchy -check -top {cdc.TOP}; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json "{out}"'
            subprocess.run([a.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=120)
            mod=json.loads(out.read_text())["modules"][cdc.TOP]
            cells=mod["cells"]
            assert not any("latch" in c["type"] for c in cells.values())
            packet=[]
            for c in cells.values():
                if c["type"]!="$mem_v2":continue
                param=c["parameters"];size=int(param["SIZE"],2)
                if size<=16:continue
                actual={k:int(param[k],2) for k in ("WIDTH","SIZE","RD_PORTS","WR_PORTS","RD_CLK_ENABLE","WR_CLK_ENABLE")}
                assert actual=={"WIDTH":8,"SIZE":size,"RD_PORTS":1,"WR_PORTS":1,"RD_CLK_ENABLE":1,"WR_CLK_ENABLE":1},actual
                assert set(param["INIT"])=={"x"}
                packet.append(size)
            assert sorted(packet)==[1514,1514,8192,8192],packet
            for name,clock in [("nic.core.nic.run_sync","h_clk"),("nic.core.nic.ack_sync","clk"),("nic.core.nic.transport.request_sync","clk"),("nic.core.nic.transport.response_sync","h_clk"),("nic.core.nic.transport.h_up_sync","clk"),("nic.core.nic.transport.d_up_sync","h_clk"),("nic.admin_transport.admin_mailbox.request_sync","clk"),("nic.admin_transport.admin_mailbox.response_sync","a_clk"),("nic.admin_transport.admin_mailbox.h_up_sync","clk"),("nic.admin_transport.admin_mailbox.d_up_sync","a_clk")]:
                net=mod["netnames"][name];bits=net["bits"]
                assert len(bits)==2 and net["attributes"].get("async_reg")=="true"
                driver=[c for c in cells.values() if bits[0] in c["connections"].get("Q",[])]
                assert len(driver)==1 and driver[0]["connections"]["CLK"]==mod["ports"][clock]["bits"]
                assert driver[0]["connections"]["Q"]==bits and driver[0]["connections"]["D"][1]==bits[0]
                uses=[(n,k) for n,c in cells.items() for k,v in c["connections"].items()
                    if c["port_directions"][k]=="input" and bits[0] in v]
                assert len(uses)==1,uses
            for prefix,host,rw,sw in [
                ("nic.core.nic.transport","h_clk",183,186),
                ("nic.admin_transport.admin_mailbox","a_clk",195,397)]:
                for launch,capture,width,source_clock,dest_clock in [
                    ("h_launch","d_capture",rw,host,"clk"),("d_launch","h_capture",sw,"clk",host)]:
                    l=mod["netnames"][prefix+"."+launch]["bits"];r=mod["netnames"][prefix+"."+capture]["bits"]
                    assert len(l)==len(r)==width and len(set(l))==len(set(r))==width
                    ld=[c for c in cells.values() if c["connections"].get("Q")==l]
                    rd=[c for c in cells.values() if c["connections"].get("Q")==r]
                    assert len(ld)==len(rd)==1
                    assert ld[0]["connections"]["CLK"]==mod["ports"][source_clock]["bits"]
                    assert rd[0]["connections"]["CLK"]==mod["ports"][dest_clock]["bits"]
                    if rd[0]["connections"]["D"]!=l:
                        mux=[c for c in cells.values() if c["type"]=="$mux" and c["connections"].get("Y")==rd[0]["connections"]["D"]]
                        assert len(mux)==1 and l in (mux[0]["connections"]["A"],mux[0]["connections"]["B"])
            print("PASS 961 ordered bundled data bits across distinct mailbox bank pairs")
            print("PASS retained-owner actual NIC: zero SCC/latches, exact control synchronizers, four synchronous packet memories")

#!/usr/bin/env python3
"""Actual supervised NE2000 RTL with separate NIC-clock administration."""
import test_ne2000_host_cdc_frontend as cdc

cdc.FILES=(*cdc.FILES,"atlas_ne2000_host_cdc_frontend","atlas_ne2000_supervisor")
cdc.TOP="atlas_ne2000_supervised_frontend"
cdc.TB="tb_ne2000_supervised_frontend"
cdc.MUTANTS={
    "external_loss_erases_admin": (".clk(clk),.rst(rst),.loss(loss)",".clk(clk),.rst(rst||loss),.loss(loss)"),
    "false_drain": (".stopped(stopped),.drained(drained),.active(active)",".stopped(stopped),.drained(nic_drained),.active(active)"),
    "unqualified_peer": (".peer_reset_confirmed(peer_proof),.open_valid", ".peer_reset_confirmed(peer_reset_confirmed),.open_valid"),
    "false_open": (".host_ticket(host_ticket),.open_accepted(open_accepted)",".host_ticket(host_ticket),.open_accepted(1'b1)"),
    "false_abort": (".host_abort_accepted(host_abort_accepted));",".host_abort_accepted(1'b1));"),
    "no_transport_reset": (".stop(stop),.transport_reset(transport_reset),.stopped(stopped)",".stop(stop),.transport_reset(1'b0),.stopped(stopped)"),
    "no_normal_revoke": (".clk(clk),.h_clk(h_clk),.rst(rst),.quiesce(quiesce)",".clk(clk),.h_clk(h_clk),.rst(rst),.quiesce(1'b0)"),
    "wrong_abort_ticket": (".host_abort_valid(host_abort_valid),.host_abort_ticket(host_abort_ticket)",".host_abort_valid(host_abort_valid),.host_abort_ticket(host_abort_ticket^64'h100000000)"),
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
            print(f"PASS {len(cdc.MUTANTS)} deliberate supervisor binding defects rejected")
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
            for name,clock in [("nic.run_sync","h_clk"),("nic.ack_sync","clk")]:
                net=mod["netnames"][name];bits=net["bits"]
                assert len(bits)==2 and net["attributes"].get("async_reg")=="true"
                driver=[c for c in cells.values() if bits[0] in c["connections"].get("Q",[])]
                assert len(driver)==1 and driver[0]["connections"]["CLK"]==mod["ports"][clock]["bits"]
                assert driver[0]["connections"]["Q"]==bits and driver[0]["connections"]["D"][1]==bits[0]
                uses=[(n,k) for n,c in cells.items() for k,v in c["connections"].items()
                    if c["port_directions"][k]=="input" and bits[0] in v]
                assert len(uses)==1,uses
            print("PASS actual supervised NIC: zero SCC/latches, exact control synchronizers, four synchronous packet memories")

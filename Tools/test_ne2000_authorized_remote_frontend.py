#!/usr/bin/env python3
"""One actual NIC with retained allocator and coherent grant handoff."""
import argparse,subprocess,tempfile,shutil,zlib,json
from pathlib import Path
HW=Path(__file__).resolve().parents[1]/"Hardware"
RTL=("atlas_ne2000_bulk_remote_frontend","atlas_ne2000_grant_handoff","atlas_ne2000_service_authority","atlas_ne2000_bulk_rx_remote_frontend","atlas_ne2000_bulk_tx_cdc","atlas_ne2000_bulk_launch_cdc","atlas_ne2000_bulk_stage_cdc_frontend","atlas_ne2000_bulk_stage_cdc","atlas_ne2000_cdc_mailbox",
     "atlas_ne2000_bulk_duplex_word_frontend","atlas_ne2000_bulk_tx_word","atlas_ne2000_bulk_rx_handoff",
     "atlas_ne2000_bulk_rx_stage","atlas_ne2000_host_rx_frontend","atlas_ne2000_host_full_frontend",
     "atlas_ne2000_host_tx_guard","atlas_ne2000_rx_frontend","atlas_ne2000_session_guard","atlas_ne2000_host_rx_guard",
     "atlas_ne2000_probe","atlas_ne2000_rx_stage","atlas_ne2000_rx_plan","atlas_ne2000_rx_writer",
     "atlas_ne2000_tx_frontend","atlas_ne2000_tx_plan","atlas_ne2000_tx_snapshot")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path)
    p.add_argument("--source",type=Path,default=HW/"atlas_ne2000_authorized_remote_frontend.sv")
    p.add_argument("--ratio",type=int,nargs=2);p.add_argument("--mutations",action="store_true");p.add_argument("--yosys",type=Path)
    a=p.parse_args()
    if a.iverilog_root:
        tool=a.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:p.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);binary=path/"sim"
        payload=bytes.fromhex("024154160001")+bytes((k*17+23)&255 for k in range(54))
        packet=bytes((1,0x47,64,0))+payload+zlib.crc32(payload).to_bytes(4,"little")
        (path/"packet.hex").write_text(packet.hex("\n")+"\n")
        maximum=b"\xff"*6+bytes((k*107+9)&255 for k in range(1508))
        packet=bytes((0x21,0x7d,0xee,0x05))+maximum+zlib.crc32(maximum).to_bytes(4,"little")
        (path/"maximum.hex").write_text(packet.hex("\n")+"\n")
        def run(src,h,d,negative=False,fault=0):
            top="tb_ne2000_authorized_remote_frontend"
            subprocess.run(cc+["-g2012","-s",top,f"-P{top}.H={h}",f"-P{top}.D={d}","-o",str(binary),str(src)]+[str(HW/(x+".sv")) for x in (*RTL,top)],check=True)
            result=subprocess.run(vv+[str(binary)],cwd=path,capture_output=True,text=True,timeout=60)
            if negative:
                assert result.returncode!=0 and "FATAL:" in result.stdout,result.stdout+result.stderr
                print(result.stdout.splitlines()[0])
            else:
                print(result.stdout,end="");result.check_returncode()
        for h,d in ([a.ratio] if a.ratio else ((5,7),(7,5),(3,19),(17,3),(5,5),(11,13))):run(a.source,h,d)



        original=a.source.read_text()
        if a.mutations:
            mutations=[
                ("stage actual launch bypass",".h_req_valid(h_req_valid&&h_request_authorized)",".h_req_valid(h_req_valid)"),
                ("control actual launch bypass",".c_req_valid(c_req_valid&&h_request_authorized)",".c_req_valid(c_req_valid)"),
                ("TX actual launch bypass",".t_req_valid(t_req_valid&&h_request_authorized)",".t_req_valid(t_req_valid)"),
                ("stage visible ready bypass","h_req_ready=h_request_authorized&&core_h_ready","h_req_ready=h_request_authorized||core_h_ready"),
                ("control denied bypass","c_req_valid&&(!h_request_authorized||core_c_denied)","core_c_denied"),
                ("TX denied bypass","t_req_valid&&(!h_request_authorized||core_t_denied)","core_t_denied"),
                ("reader incorrectly tied to new requests",".h_fence(!h_reader_authorized),.h_authorized(h_reader_authorized)",".h_fence(!h_request_authorized),.h_authorized(h_request_authorized)"),
                ("actual owner drain bypass",".d_quiescent(drained)",".d_quiescent(1'b1)"),
                ("only lane drain considered",".d_quiescent(drained)",".d_quiescent(stopped&&control_stopped&&tx_stopped)"),
                ("grant peer permanently high",".d_peer_confirmed(d_grant_peer_confirmed)",".d_peer_confirmed(1'b1)"),
                ("allocator reset destroys retained lease high-water",".clk(h_clk),.rst(rst),.external_fence",".clk(h_clk),.rst(rst||transport_reset),.external_fence"),
                ("untrusted peer for grant",".d_peer_confirmed(d_grant_peer_confirmed)",".d_peer_confirmed(peer_reset_confirmed)"),
                ("fabricated local NIC peer withdrawal",".ingress_fence(!d_authorized||d_local_fence)",".peer_reset_confirmed(peer_reset_confirmed&&d_authorized),.ingress_fence(!d_authorized||d_local_fence)"),
            ]
            for name,before,after in mutations:
                assert original.count(before)==1,(name,before)
                mutant=path/"mutant.sv";mutant.write_text(original.replace(before,after))
                run(mutant,5,7,negative=True)
                print("Rejected:",name)
        if a.yosys:
            top="atlas_ne2000_authorized_remote_frontend";raw=path/"shape.json"
            def synth(name,files):
                cmd="read_verilog -sv "+" ".join(map(str,files))+f"; hierarchy -check -top {name}; proc; flatten; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json {raw}"
                subprocess.run([str(a.yosys.resolve()),"-Q","-T","-q","-p",cmd],check=True)
                return json.loads(raw.read_text())["modules"][name]
            files=[HW/(x+".sv") for x in RTL]
            base=synth("atlas_ne2000_bulk_remote_frontend",files)
            def mem_shapes(m):
                return sorted(tuple(int(c["parameters"][k],2) for k in ("SIZE","WIDTH","RD_PORTS","WR_PORTS","RD_CLK_ENABLE","WR_CLK_ENABLE")) for c in m["cells"].values() if c["type"]=="$mem_v2")
            def audit(src):
                m=synth(top,[src,*files]);cells=m["cells"];nets=m["netnames"]
                assert mem_shapes(m)==mem_shapes(base),"underlying memory shapes changed"
                assert not any("latch" in c["type"] for c in cells.values())
                def bits(n):
                    assert n in nets,("missing expected crossing",n)
                    return nets[n]["bits"]
                def registers(clock):
                    reg={}
                    for c in cells.values():
                        if "dff" not in c["type"]:continue
                        con=c["connections"]
                        if con["CLK"]!=bits(clock):continue
                        assert int(c["parameters"]["CLK_POLARITY"],2)==1
                        reg.update(zip(con["Q"],con["D"]))
                    return reg
                def from_input(d,q):
                    if d==q:return True
                    for c in cells.values():
                        con=c["connections"]
                        if c["type"]=="$mux" and d in con["Y"]:
                            k=con["Y"].index(d)
                            if q in (con["A"][k],con["B"][k]) and "0" in (con["A"][k],con["B"][k]):return True
                    return False
                allowed={}
                controls=(
                    ("core.rx.staged.staging.mailbox_inst.request_sync","clk","core.rx.staged.staging.mailbox_inst.req_toggle"),
                    ("core.rx.staged.staging.mailbox_inst.response_sync","h_clk","core.rx.staged.staging.mailbox_inst.reply_toggle"),
                    ("core.rx.staged.staging.mailbox_inst.h_up_sync","clk","core.rx.staged.staging.mailbox_inst.h_up"),
                    ("core.rx.staged.staging.mailbox_inst.d_up_sync","h_clk","core.rx.staged.staging.mailbox_inst.d_up"),
                    ("core.rx.staged.run_sync","h_clk","core.rx.staged.run_enable"),
                    ("core.rx.staged.ack_sync","clk","core.rx.staged.ack"),
                    ("core.rx.staged.idle_sync","clk","core.rx.staged.h_idle_proof"),
                    ("core.rx.control.mailbox_inst.request_sync","clk","core.rx.control.mailbox_inst.req_toggle"),
                    ("core.rx.control.mailbox_inst.response_sync","h_clk","core.rx.control.mailbox_inst.reply_toggle"),
                    ("core.rx.control.mailbox_inst.h_up_sync","clk","core.rx.control.mailbox_inst.h_up"),
                    ("core.rx.control.mailbox_inst.d_up_sync","h_clk","core.rx.control.mailbox_inst.d_up"),
                    ("core.rx.c_run_sync","h_clk","core.rx.c_run_enable"),
                    ("core.rx.c_ack_sync","clk","core.rx.c_ack"),
                    ("core.rx.c_idle_sync","clk","core.rx.c_idle_proof"),
                    ("core.tx.mailbox_inst.request_sync","clk","core.tx.mailbox_inst.req_toggle"),
                    ("core.tx.mailbox_inst.response_sync","h_clk","core.tx.mailbox_inst.reply_toggle"),
                    ("core.tx.mailbox_inst.h_up_sync","clk","core.tx.mailbox_inst.h_up"),
                    ("core.tx.mailbox_inst.d_up_sync","h_clk","core.tx.mailbox_inst.d_up"),
                    ("core.t_run_sync","h_clk","core.t_run_enable"),
                    ("core.t_ack_sync","clk","core.t_ack"),
                    ("core.t_idle_sync","clk","core.t_idle_proof"),
                    ("grant.offer_sync","clk","grant.h_offer"),
                    ("grant.commit_sync","clk","grant.h_commit"),
                    ("grant.ack_sync","h_clk","grant.d_ack"),
                    ("grant.live_sync","h_clk","grant.d_live_mark"),
                    ("grant.reject_sync","h_clk","grant.d_reject"),
                    ("grant.h_up_sync","clk","grant.h_up"),
                    ("grant.d_up_sync","h_clk","grant.d_up"))
                for name,clock,src in controls:
                    stage=bits(name);reg=registers(clock);source=bits(src)[0]
                    assert len(stage)==2 and all(q in reg for q in stage)
                    assert source in registers("clk" if clock=="h_clk" else "h_clk"),src
                    assert from_input(reg[stage[0]],source) and from_input(reg[stage[1]],stage[0]),name
                    allowed[stage[0]]=source
                resets=(
                    ("core.rx.staged.staging.mailbox_inst.h_reset_release","h_clk"),("core.rx.staged.staging.mailbox_inst.d_reset_release","clk"),
                    ("core.rx.staged.staging.h_release","h_clk"),("core.rx.staged.staging.d_release","clk"),
                    ("core.rx.staged.h_control_release","h_clk"),("core.rx.staged.d_control_release","clk"),
                    ("core.rx.control.mailbox_inst.h_reset_release","h_clk"),("core.rx.control.mailbox_inst.d_reset_release","clk"),
                    ("core.rx.control.h_release","h_clk"),("core.rx.control.d_release","clk"),
                    ("core.rx.c_h_release","h_clk"),("core.rx.c_d_release","clk"),
                    ("core.tx.mailbox_inst.h_reset_release","h_clk"),("core.tx.mailbox_inst.d_reset_release","clk"),
                    ("core.tx.h_release","h_clk"),("core.tx.d_release","clk"),
                    ("core.t_h_release","h_clk"),("core.t_d_release","clk"),("grant.h_release","h_clk"),("grant.d_release","clk"))
                for name in [x[0] for x in controls]+[x[0] for x in resets]:
                    first=bits(name)[0]
                    uses=[(c["type"],port) for c in cells.values() for port,connections in c["connections"].items()
                          if c["port_directions"][port]=="input" and first in connections]
                    assert len(uses)==1 and uses[0][1]=="D",(name,uses)
                for name,clock in resets:
                    stage=bits(name);cc=[c for c in cells.values() if c["type"]=="$adff" and c["connections"]["Q"]==stage]
                    # Optimizer may merge identical release chains; their
                    # names/bit pairs must still identify exact reset release.
                    assert len(cc)==1,name
                    c=cc[0]
                    assert c["connections"]["ARST"]==bits("core.tx_reset") and c["connections"]["CLK"]==bits(clock),name
                    assert int(c["parameters"]["ARST_POLARITY"],2)==1 and int(c["parameters"]["ARST_VALUE"],2)==0
                    assert c["connections"]["D"]==["1",stage[0]],name
                for launch,capture,clock,width in (
                        ("core.rx.staged.staging.mailbox_inst.h_launch","core.rx.staged.staging.mailbox_inst.d_capture","clk",315),
                        ("core.rx.staged.staging.mailbox_inst.d_launch","core.rx.staged.staging.mailbox_inst.h_capture","h_clk",302),
                        ("core.rx.staged.h_stop_bundle","core.rx.staged.d_stop_bundle","clk",193),
                        ("core.rx.control.mailbox_inst.h_launch","core.rx.control.mailbox_inst.d_capture","clk",267),
                        ("core.rx.control.mailbox_inst.d_launch","core.rx.control.mailbox_inst.h_capture","h_clk",276),
                        ("core.tx.mailbox_inst.h_launch","core.tx.mailbox_inst.d_capture","clk",268),
                        ("core.tx.mailbox_inst.d_launch","core.tx.mailbox_inst.h_capture","h_clk",386),
                        ("grant.h_launch","grant.d_capture","clk",192),
                        ("grant.d_capture","grant.h_echo","h_clk",192)):
                    aa,bb=bits(launch),bits(capture);reg=registers(clock)
                    assert len(aa)==len(bb)==width
                    assert all(q in reg and from_input(reg[q],v) for v,q in zip(aa,bb)),capture
                    allowed.update(zip(bb,aa))
                # Propagate domain provenance through flattened combinational
                # cells. The shared memory is exclusively local NIC domain.
                # All other cross-domain register inputs must be exact
                # verified mailbox/status/stop-bundle capture bits.
                provenance={}
                for clock,mask in (("h_clk",1),("clk",2)):
                    for q in registers(clock):provenance[q]=mask
                for n,p in m["ports"].items():
                    if p["direction"]=="input" and n not in ("h_clk","clk","rst","transport_reset"):
                        mask=1 if n.startswith(("h_","c_req_","c_rsp_","t_req_","t_rsp_")) else 2
                        for b in p["bits"]:
                            if isinstance(b,int):provenance[b]=mask
                combinational=[]
                for c in cells.values():
                    if "dff" in c["type"]:continue
                    con=c["connections"]
                    inp=[b for port,bb in con.items() if c["port_directions"][port]=="input" for b in bb if isinstance(b,int)]
                    out=[b for port,bb in con.items() if c["port_directions"][port]=="output" for b in bb if isinstance(b,int)]
                    if c["type"]=="$mem_v2":
                        for b in out:provenance[b]=2
                        # All actual RAM clocks and data/control stay local.
                        assert all(b in bits("clk") or isinstance(b,str) for x in ("RD_CLK","WR_CLK") for b in con[x]),c["type"]
                    else:combinational.append((inp,out))
                changed=True
                while changed:
                    changed=False
                    for inp,out in combinational:
                        mask=0
                        for b in inp:mask|=provenance.get(b,0)
                        for b in out:
                            old=provenance.get(b,0);new=old|mask
                            if old!=new:provenance[b]=new;changed=True
                for c in cells.values():
                    con=c["connections"]
                    if c["type"]=="$mem_v2":
                        assert all(not(provenance.get(b,0)&1) for p,bb in con.items() if c["port_directions"][p]=="input" for b in bb),"host feeds actual NIC memory"
                    if "dff" not in c["type"]:continue
                    assert con["CLK"] in (bits("clk"),bits("h_clk")),c["type"]
                    clock="h_clk" if con["CLK"]==bits("h_clk") else "clk";other=2 if clock=="h_clk" else 1
                    for q,d in zip(con["Q"],con["D"]):
                        if provenance.get(d,0)&other:
                            assert q in allowed and from_input(d,allowed[q]),(q,d,clock)
                    for port,bb in con.items():
                        if port in ("D","Q","CLK") or c["port_directions"][port]!="input":continue
                        assert all(not(provenance.get(b,0)&other) for b in bb),(port,clock)
                for n,p in m["ports"].items():
                    if p["direction"]=="output":
                        other=2 if n.startswith(("h_","c_req_","c_rsp_","t_req_","t_rsp_")) or n in ("c_drained","c_quarantined","c_fault","t_drained","t_quarantined","t_fault","t_descriptor_valid","t_descriptor_ticket","t_descriptor_length","t_word_data","t_word_be","t_word_last","t_word_fault","t_release_ready","t_complete_ready") else 1
                        assert all(not(provenance.get(b,0)&other) for b in p["bits"]),("output",n)
                ff=sum(int(c["parameters"]["WIDTH"],2) for c in cells.values() if "dff" in c["type"])
                print("PASS generic flattened actual NIC CDC",ff,"FF bits, exact 2391 bundled capture bits, 28 controls/20 reset names, unchanged memories, no other raw crossings/SCC/latch")
            audit(a.source)

            if a.mutations:
                for name,before,after in (
                    ("raw source quiescence proof",".d_quiescent(drained)",".d_quiescent(h_drained)"),
                    ("raw source tuple in actual NIC",".service_authorized(d_authorized)",".service_authorized(h_source_authorized)"),
                    ("raw destination reader",".h_fence(!h_reader_authorized)",".h_fence(!d_authorized)"),
                ):
                    assert original.count(before)==1,(name,before)
                    mutant=path/"structural_mutant.sv";mutant.write_text(original.replace(before,after))
                    try:audit(mutant)
                    except (AssertionError,KeyError) as e:print("Rejected structural:",name,str(e)[:160])
                    else:raise AssertionError("structural defect escaped: "+name)
if __name__=="__main__":main()

#!/usr/bin/env python3
"""One actual duplex NIC with independent RX-stage, RX-control and TX CDC."""
import argparse,subprocess,tempfile,shutil,zlib,json
from pathlib import Path
HW=Path(__file__).resolve().parents[1]/"Hardware"
RTL=("atlas_ne2000_bulk_rx_remote_frontend","atlas_ne2000_bulk_tx_cdc","atlas_ne2000_bulk_launch_cdc","atlas_ne2000_bulk_stage_cdc_frontend","atlas_ne2000_bulk_stage_cdc","atlas_ne2000_cdc_mailbox",
     "atlas_ne2000_bulk_duplex_word_frontend","atlas_ne2000_bulk_tx_word","atlas_ne2000_bulk_rx_handoff",
     "atlas_ne2000_bulk_rx_stage","atlas_ne2000_host_rx_frontend","atlas_ne2000_host_full_frontend",
     "atlas_ne2000_host_tx_guard","atlas_ne2000_rx_frontend","atlas_ne2000_session_guard","atlas_ne2000_host_rx_guard",
     "atlas_ne2000_probe","atlas_ne2000_rx_stage","atlas_ne2000_rx_plan","atlas_ne2000_rx_writer",
     "atlas_ne2000_tx_frontend","atlas_ne2000_tx_plan","atlas_ne2000_tx_snapshot")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path)
    p.add_argument("--source",type=Path,default=HW/"atlas_ne2000_bulk_remote_frontend.sv")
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
            top="tb_ne2000_bulk_remote_frontend"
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
            mutations=(
                ("lost actual TX drain proof",".external_tx_drained(tx_stopped)",".external_tx_drained(1'b1)",5,7),
                ("artificially fresh peer proof",".external_tx_drained(tx_stopped)",".external_tx_drained(tx_stopped),.peer_reset_confirmed(peer_reset_confirmed&&tx_stopped)",5,7),
                ("TX stop ignored","wire t_run_wanted=active&&!tx_stop;","wire t_run_wanted=active;",5,7),
                ("TX session ignored","wire t_run_wanted=active&&!tx_stop;","wire t_run_wanted=!tx_stop;",5,7),
                ("destination idle not host stopped","t_state==STOPPED&&t_idle_sync[1]&&td_drained","td_drained",5,7),
                ("TX START stale-low","START:if(t_ack_sync[1])t_state<=t_run_wanted?RUNNING:STOP_WAIT;","START:if(!t_run_wanted)t_state<=STOPPED;else if(t_ack_sync[1])t_state<=RUNNING;",5,7),
                ("TX ack ignores held reply","else if(t_drained)t_ack<=0;","else t_ack<=0;",5,7),
                ("TX startup idle bypass","t_state==STOPPED&&t_idle_sync[1]&&td_drained","t_state==STOPPED&&td_drained",7,5),
                ("destructive transport reset to NIC",".external_tx_drained(tx_stopped)",".external_tx_drained(tx_stopped),.rst(rst||transport_reset)",5,7),
                ("TX mailbox loss not coordinated",".reset(tx_reset)",".reset(rst)",5,7),
            )
            for name,before,after,h,d in mutations:
                assert original.count(before)==1,(name,before)
                mutant=path/"mutant.sv";mutant.write_text(original.replace(before,after))
                run(mutant,h,d,negative=True)
                print("Rejected:",name)
        if a.yosys:
            top="atlas_ne2000_bulk_remote_frontend";raw=path/"shape.json"
            def synth(name,files):
                cmd="read_verilog -sv "+" ".join(map(str,files))+f"; hierarchy -check -top {name}; proc; flatten; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json {raw}"
                subprocess.run([str(a.yosys.resolve()),"-Q","-T","-q","-p",cmd],check=True)
                return json.loads(raw.read_text())["modules"][name]
            files=[HW/(x+".sv") for x in RTL]
            base=synth("atlas_ne2000_bulk_rx_remote_frontend",files)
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
                    ("rx.staged.staging.mailbox_inst.request_sync","clk","rx.staged.staging.mailbox_inst.req_toggle"),
                    ("rx.staged.staging.mailbox_inst.response_sync","h_clk","rx.staged.staging.mailbox_inst.reply_toggle"),
                    ("rx.staged.staging.mailbox_inst.h_up_sync","clk","rx.staged.staging.mailbox_inst.h_up"),
                    ("rx.staged.staging.mailbox_inst.d_up_sync","h_clk","rx.staged.staging.mailbox_inst.d_up"),
                    ("rx.staged.run_sync","h_clk","rx.staged.run_enable"),
                    ("rx.staged.ack_sync","clk","rx.staged.ack"),
                    ("rx.staged.idle_sync","clk","rx.staged.h_idle_proof"),
                    ("rx.control.mailbox_inst.request_sync","clk","rx.control.mailbox_inst.req_toggle"),
                    ("rx.control.mailbox_inst.response_sync","h_clk","rx.control.mailbox_inst.reply_toggle"),
                    ("rx.control.mailbox_inst.h_up_sync","clk","rx.control.mailbox_inst.h_up"),
                    ("rx.control.mailbox_inst.d_up_sync","h_clk","rx.control.mailbox_inst.d_up"),
                    ("rx.c_run_sync","h_clk","rx.c_run_enable"),
                    ("rx.c_ack_sync","clk","rx.c_ack"),
                    ("rx.c_idle_sync","clk","rx.c_idle_proof"),
                    ("tx.mailbox_inst.request_sync","clk","tx.mailbox_inst.req_toggle"),
                    ("tx.mailbox_inst.response_sync","h_clk","tx.mailbox_inst.reply_toggle"),
                    ("tx.mailbox_inst.h_up_sync","clk","tx.mailbox_inst.h_up"),
                    ("tx.mailbox_inst.d_up_sync","h_clk","tx.mailbox_inst.d_up"),
                    ("t_run_sync","h_clk","t_run_enable"),
                    ("t_ack_sync","clk","t_ack"),
                    ("t_idle_sync","clk","t_idle_proof"))
                for name,clock,src in controls:
                    stage=bits(name);reg=registers(clock);source=bits(src)[0]
                    assert len(stage)==2 and all(q in reg for q in stage)
                    assert from_input(reg[stage[0]],source) and from_input(reg[stage[1]],stage[0]),name
                    allowed[stage[0]]=source
                resets=(
                    ("rx.staged.staging.mailbox_inst.h_reset_release","h_clk"),("rx.staged.staging.mailbox_inst.d_reset_release","clk"),
                    ("rx.staged.staging.h_release","h_clk"),("rx.staged.staging.d_release","clk"),
                    ("rx.staged.h_control_release","h_clk"),("rx.staged.d_control_release","clk"),
                    ("rx.control.mailbox_inst.h_reset_release","h_clk"),("rx.control.mailbox_inst.d_reset_release","clk"),
                    ("rx.control.h_release","h_clk"),("rx.control.d_release","clk"),
                    ("rx.c_h_release","h_clk"),("rx.c_d_release","clk"),
                    ("tx.mailbox_inst.h_reset_release","h_clk"),("tx.mailbox_inst.d_reset_release","clk"),
                    ("tx.h_release","h_clk"),("tx.d_release","clk"),
                    ("t_h_release","h_clk"),("t_d_release","clk"))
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
                    assert c["connections"]["ARST"]==bits("tx_reset") and c["connections"]["CLK"]==bits(clock),name
                    assert int(c["parameters"]["ARST_POLARITY"],2)==1 and int(c["parameters"]["ARST_VALUE"],2)==0
                    assert c["connections"]["D"]==["1",stage[0]],name
                for launch,capture,clock,width in (
                        ("rx.staged.staging.mailbox_inst.h_launch","rx.staged.staging.mailbox_inst.d_capture","clk",315),
                        ("rx.staged.staging.mailbox_inst.d_launch","rx.staged.staging.mailbox_inst.h_capture","h_clk",302),
                        ("rx.staged.h_stop_bundle","rx.staged.d_stop_bundle","clk",193),
                        ("rx.control.mailbox_inst.h_launch","rx.control.mailbox_inst.d_capture","clk",267),
                        ("rx.control.mailbox_inst.d_launch","rx.control.mailbox_inst.h_capture","h_clk",276),
                        ("tx.mailbox_inst.h_launch","tx.mailbox_inst.d_capture","clk",268),
                        ("tx.mailbox_inst.d_launch","tx.mailbox_inst.h_capture","h_clk",386)):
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
                print("PASS generic flattened actual NIC CDC",ff,"FF bits, exact 315/302/193/267/276/268/386 bundled captures, twenty-one controls/eighteen reset names, unchanged memories, no other raw crossings/SCC/latch")
            audit(a.source)

            if a.mutations:
                for name,before,after in (
                    ("raw source TX drain used as local evidence",".external_tx_drained(tx_stopped)",".external_tx_drained(t_drained)"),
                    ("TX ack first-stage used","STOP_WAIT:if(!t_ack_sync[1])","STOP_WAIT:if(!t_ack_sync[0])"),
                    ("TX host run first-stage used",".h_stop(!t_h_up||!t_run_sync[1])",".h_stop(!t_h_up||!t_run_sync[0])"),
                    ("TX idle first-stage used","t_state==STOPPED&&t_idle_sync[1]&&td_drained","t_state==STOPPED&&t_idle_sync[0]&&td_drained"),
                ):
                    assert original.count(before)==1,(name,before)
                    mutant=path/"structural_mutant.sv";mutant.write_text(original.replace(before,after))
                    try:audit(mutant)
                    except AssertionError as e:print("Rejected structural:",name,str(e)[:160])
                    else:raise AssertionError("structural defect escaped: "+name)
if __name__=="__main__":main()

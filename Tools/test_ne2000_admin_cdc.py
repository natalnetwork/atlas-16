#!/usr/bin/env python3
"""Standalone 195/397-bit admin mailbox with actual supervisor, modeled NIC."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

HW=Path(__file__).resolve().parents[1]/"Hardware"
TOP="atlas_ne2000_admin_cdc"
TB="tb_ne2000_admin_cdc"
MUTANTS={
    "no_post_loss_gap":("!rst&&!loss&&offer_enable","!rst&&!loss"),
    "no_loss_valid_gate":("d_valid&&offer_allowed","d_valid"),
    "ordinary_loss_resets_admin":(".reset(rst),.h_stop",".reset(rst||loss),.h_stop"),
    "truncate_request_epoch":("{a_cmd_epoch,a_cmd_id,a_cmd_arg,a_cmd_op}","{32'b0,a_cmd_epoch[31:0],a_cmd_id,a_cmd_arg,a_cmd_op}"),
    "swap_id_argument":("{a_cmd_epoch,a_cmd_id,a_cmd_arg,a_cmd_op}","{a_cmd_epoch,a_cmd_arg,a_cmd_id,a_cmd_op}"),
    "truncate_reply_epoch":(".d_rsp_payload({admin_rsp_epoch,admin_rsp_id", ".d_rsp_payload({32'b0,admin_rsp_epoch[31:0],admin_rsp_id"),
    "wrong_reply_id":(".d_rsp_payload({admin_rsp_epoch,admin_rsp_id,admin_rsp_arg",".d_rsp_payload({admin_rsp_epoch,admin_rsp_arg,admin_rsp_id"),
    "swap_session_ticket":("admin_rsp_status,admin_rsp_session,admin_rsp_ticket}","admin_rsp_status,admin_rsp_ticket,admin_rsp_session}"),
    "response_gated_by_loss":(".d_rsp_valid(admin_rsp_valid),",".d_rsp_valid(admin_rsp_valid&&!loss),"),
}
# Mutation of response epoch's high bits uses echoed epoch, which can
# be intentionally nonzero above bit 31 even early in lifetime.
# Gating the response during a loss could acknowledge then discard
# the supervisor reply; test specifically queues loss before capture.

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iverilog-root",type=Path)
    p.add_argument("--yosys")
    p.add_argument("--mutations",action="store_true")
    a=p.parse_args()
    if a.iverilog_root:
        root=a.iverilog_root.resolve();lib=root/"lib/x86_64-linux-gnu/ivl"
        cc=[str(root/"bin/iverilog"),"-B",str(lib)];vv=[str(root/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:p.error("Icarus required")
    src=HW/(TOP+".sv");deps=[HW/(x+".sv") for x in ("atlas_ne2000_cdc_mailbox","atlas_ne2000_supervisor")]
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        def run(source,negative=False):
            exe=path/"test.vvp"
            subprocess.run(cc+["-g2012","-s",TB,"-o",str(exe),str(source),*[str(x) for x in deps],str(HW/(TB+".sv"))],check=True)
            r=subprocess.run(vv+[str(exe)],capture_output=True,text=True,timeout=30)
            if negative:
                assert r.returncode and "FATAL:" in r.stdout and "check " in r.stdout,r.stdout+r.stderr
                print(r.stdout.splitlines()[0])
            else:
                print(r.stdout,end="");r.check_returncode()
        run(src)
        if a.mutations:
            original=src.read_text()
            for name,(old,new) in MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mutant=path/(name+".sv");mutant.write_text(original.replace(old,new))
                print("Reject",name,flush=True);run(mutant,True)
            print(f"PASS {len(MUTANTS)} deliberate admin CDC defects rejected")
        if a.yosys:
            out=path/"shape.json"
            cmd=f'read_verilog -sv "{src}" "{deps[0]}"; hierarchy -check -top {TOP}; flatten; proc; opt; check -assert; scc -expect 0; write_json "{out}"'
            subprocess.run([a.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=60)
            mod=json.loads(out.read_text())["modules"][TOP]
            cells=mod["cells"];net=mod["netnames"];ports=mod["ports"]
            assert not any("latch" in c["type"] for c in cells.values())
            def bits(name):return net["admin_mailbox."+name]["bits"]
            for launch,capture,width,source_clock,dest_clock in [
                ("h_launch","d_capture",195,"a_clk","clk"),
                ("d_launch","h_capture",397,"clk","a_clk")]:
                l=bits(launch);r=bits(capture)
                assert len(l)==len(r)==width and len(set(l))==len(set(r))==width
                ld=[c for c in cells.values() if c["connections"].get("Q")==l]
                rd=[c for c in cells.values() if c["connections"].get("Q")==r]
                assert len(ld)==len(rd)==1
                assert ld[0]["connections"]["CLK"]==ports[source_clock]["bits"]
                assert rd[0]["connections"]["CLK"]==ports[dest_clock]["bits"]
                # Yosys may place reset muxes before capture D. Verify exact
                # source bank enters one corresponding mux vector or D directly.
                if rd[0]["connections"]["D"]!=l:
                    mux=[c for c in cells.values() if c["type"]=="$mux" and c["connections"].get("Y")==rd[0]["connections"]["D"]]
                    assert len(mux)==1 and l in (mux[0]["connections"]["A"],mux[0]["connections"]["B"])
            for chain,clock in [("request_sync","clk"),("response_sync","a_clk"),("h_up_sync","clk"),("d_up_sync","a_clk")]:
                b=bits(chain);assert len(b)==2 and net["admin_mailbox."+chain]["attributes"].get("async_reg")=="true"
                driver=[c for c in cells.values() if b[0] in c["connections"].get("Q",[])]
                assert len(driver)==1 and driver[0]["connections"]["CLK"]==ports[clock]["bits"]
                assert driver[0]["connections"]["Q"]==b
                uses=[(n,k) for n,c in cells.items() for k,v in c["connections"].items() if c["port_directions"][k]=="input" and b[0] in v]
                assert len(uses)==1,uses
            print("PASS admin CDC generic synthesis: 592 ordered payload bits, four control synchronizers, no SCC/latches")
if __name__=="__main__":main()

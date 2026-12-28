#!/usr/bin/env python3
"""Retained source-clock admin owner; controlled wire endpoint, offline only."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

HW = Path(__file__).resolve().parents[1]/"Hardware"
TOP = "atlas_ne2000_admin_owner"
TB = "tb_ne2000_admin_owner"
MUTANTS = {
    "clear_on_fence": ("if(rst)begin", "if(rst||ingress_fence)begin"),
    "wire_offer_gated_by_fence": ("assign command_valid=!rst&&view_state==OFFER;",
                                  "assign command_valid=!rst&&!ingress_fence&&view_state==OFFER;"),
    "wire_reply_gated_by_fence": ("assign response_ready=!rst&&view_state==WAIT_REPLY;",
                                  "assign response_ready=!rst&&!ingress_fence&&view_state==WAIT_REPLY;"),
    "ignore_lifetime": ("access_lifetime==view_lifetime&&access_generation==view_generation",
                        "access_generation==view_generation"),
    "ignore_generation": ("access_lifetime==view_lifetime&&access_generation==view_generation",
                          "access_lifetime==view_lifetime"),
    "ignore_expected_last": ("!(&last_id)&&offer_expected_last==last_id", "!(&last_id)"),
    "no_offer_rearm": ("&&view_state==IDLE&&offer_armed&&", "&&view_state==IDLE&&"),
    "no_retire_rearm": ("&&view_state==REPLY&&retire_armed&&retire_key==view_key",
                       "&&view_state==REPLY&&retire_key==view_key"),
    "retire_wrong_key": ("&&retire_key==view_key;", ";"),
    "reply_wrong_epoch": ("response_key==view_key&&", "response_key[130:0]==view_key[130:0]&&"),
    "reply_wrong_id": ("response_key==view_key&&", "{response_key[194:131],response_key[66:0]}=={view_key[194:131],view_key[66:0]}&&"),
    "reply_wrong_arg": ("response_key==view_key&&", "{response_key[194:67],response_key[2:0]}=={view_key[194:67],view_key[2:0]}&&"),
    "reply_wrong_opcode": ("response_key==view_key&&", "response_key[194:3]==view_key[194:3]&&"),
    "accept_reserved_result": ("&&response[137:136]!=2'b11", ""),
    "corrupt_snapshot": ("view_response<=response;", "view_response<={1'b0,response[395:0]};"),
    "forget_retired_history": ("REPLY:if(retire_valid&&retire_ready)view_state<=IDLE;",
                               "REPLY:if(retire_valid&&retire_ready)begin view_state<=IDLE;view_response_valid<=0;end"),
    "nonsticky_lifetime": ("if(bad_lifetime)identity_fault<=1;", "identity_fault<=bad_lifetime;"),
    "wrap_id": ("!(&last_id)&&offer_expected_last==last_id", "offer_expected_last==last_id"),
    "wrap_generation": ("if(&view_generation)generation_exhausted<=1;\n                else view_generation<=view_generation+64'd1;",
                         "view_generation<=view_generation+64'd1;"),
}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iverilog-root",type=Path)
    p.add_argument("--yosys")
    p.add_argument("--mutations",action="store_true")
    a=p.parse_args()
    if a.iverilog_root:
        r=a.iverilog_root.resolve(); lib=r/"lib/x86_64-linux-gnu/ivl"
        cc=[str(r/"bin/iverilog"),"-B",str(lib)];vv=[str(r/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:p.error("Icarus required")
    source=HW/(TOP+".sv")
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t)
        def run(src,bad=False):
            exe=tmp/"test.vvp"
            subprocess.run(cc+["-g2012","-s",TB,"-o",str(exe),str(src),str(HW/(TB+".sv"))],check=True)
            r=subprocess.run(vv+[str(exe)],capture_output=True,text=True,timeout=30)
            if bad:
                assert r.returncode and "FATAL:" in r.stdout and "check " in r.stdout,r.stdout+r.stderr
                print(r.stdout.splitlines()[0])
            else:
                print(r.stdout,end="");r.check_returncode()
        run(source)
        if a.mutations:
            original=source.read_text()
            for name,(old,new) in MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mutant=tmp/(name+".sv");mutant.write_text(original.replace(old,new))
                print("Reject",name,flush=True);run(mutant,True)
            print(f"PASS {len(MUTANTS)} deliberate retained-owner defects rejected")
        if a.yosys:
            out=tmp/"netlist.json"
            cmd=f'read_verilog -sv "{source}"; hierarchy -check -top {TOP}; proc; opt; check -assert; scc -expect 0; write_json "{out}"'
            subprocess.run([a.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=60)
            cells=json.loads(out.read_text())["modules"][TOP]["cells"]
            assert not any("latch" in c["type"] for c in cells.values())
            print("PASS generic synthesis: no undriven signals, SCCs or latches")
if __name__=="__main__":main()

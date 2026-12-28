#!/usr/bin/env python3
"""Isolated NIC-clock trusted admin endpoint contract; no physical HPS."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
import json

HW = Path(__file__).resolve().parents[1] / "Hardware"
TOP = "atlas_ne2000_supervisor"
TB = "tb_ne2000_supervisor"
MUTANTS = {
    "no_epoch": ("cmd_epoch==epoch&&cmd_id>high_water", "cmd_id>high_water"),
    "truncate_id": ("cmd_id>high_water", "cmd_id[31:0]>high_water[31:0]"),
    "no_replay_check": ("cmd_id>high_water", "cmd_id!=0"),
    "ignore_loss": ("!rst&&!loss&&!exhausted&&!reply_q", "!rst&&!exhausted&&!reply_q"),
    "repeat_loss": ("loss&&!loss_q", "loss"),
    "no_proof": ("proof_armed&&peer_reset_confirmed", "peer_reset_confirmed"),
    "proof_during_reset": ("if(loss||invalidate||revoke_q||reset_q)proof_armed", "if(loss||invalidate)proof_armed"),
    "no_drain_revoke": ("stop_q&&drained&&active", "stop_q&&active"),
    "no_drain_open": ("stop_q&&drained&&!active", "stop_q&&!active"),
    "false_open_success": ("open_valid&&open_accepted", "open_valid"),
    "no_exact_abort": ("host_pending&&cmd_arg==host_ticket&&host_abort_ready", "host_pending&&host_abort_ready"),
    "false_rearm": ("else if(!cmd_valid)offer_armed<=1;", "else offer_armed<=1;"),
    "no_reply_lock": ("!exhausted&&!reply_q&&offer_armed", "!exhausted&&offer_armed"),
    "wrap_epoch": ("if(epoch_full)exhausted<=1;\n       else epoch<=epoch+64'd1;", "epoch<=epoch+64'd1;"),
}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iverilog-root", type=Path)
    p.add_argument("--yosys")
    p.add_argument("--mutations", action="store_true")
    a=p.parse_args()
    if a.iverilog_root:
        r=a.iverilog_root.resolve()
        lib=r/"lib/x86_64-linux-gnu/ivl"
        cc=[str(r/"bin/iverilog"),"-B",str(lib)]
        vv=[str(r/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")]
        vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]: p.error("Icarus required")
    src=HW/(TOP+".sv")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        def run(source,negative=False):
            exe=path/"test.vvp"
            subprocess.run(cc+["-g2012","-s",TB,"-o",str(exe),str(source),str(HW/(TB+".sv"))],check=True)
            result=subprocess.run(vv+[str(exe)],capture_output=True,text=True,timeout=30)
            if negative:
                assert result.returncode and "FATAL:" in result.stdout, result.stdout+result.stderr
                print(result.stdout.splitlines()[0])
            else:
                print(result.stdout,end="")
                result.check_returncode()
        run(src)
        if a.mutations:
            original=src.read_text()
            for name,(old,new) in MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mutant=path/(name+".sv")
                mutant.write_text(original.replace(old,new))
                print("Reject",name,flush=True)
                run(mutant,True)
            print(f"PASS {len(MUTANTS)} deliberate administrative contract defects rejected")
        if a.yosys:
            out=path/"shape.json"
            cmd=f'read_verilog -sv "{src}"; hierarchy -check -top {TOP}; proc; opt; check -assert; scc -expect 0; write_json "{out}"'
            subprocess.run([a.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=60)
            cells=json.loads(out.read_text())["modules"][TOP]["cells"]
            assert not any("latch" in c["type"] for c in cells.values())
            print("PASS generic synthesis: zero SCCs/latches, no undriven signal")
if __name__=="__main__":
    main()

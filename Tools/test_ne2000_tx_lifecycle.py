#!/usr/bin/env python3
"""Actual guest TXP, opt-in session admission, authoritative drain and local abort."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
MUTANTS=(
    ("admission bypass","frontend",".tx_admit_ready(stage_start_ready&&admission_open)",".tx_admit_ready(stage_start_ready)"),
    ("ignore pending in drain","frontend","!tx_pending&&!tx_reserved&&!tx_owned","!tx_reserved&&!tx_owned"),
    ("abort while admission open","frontend","ENABLE_HOST_CONTROL&&!host_admit&&host_abort_valid","ENABLE_HOST_CONTROL&&host_abort_valid"),
    ("normal completion while closed","frontend",".tx_complete_valid(complete_valid&&admission_open)",".tx_complete_valid(complete_valid)"),
    ("abort ticket truncated","probe","tx_local_abort_ticket==tx_ticket","tx_local_abort_ticket[31:0]==tx_ticket[31:0]"),
    ("abort bypasses reservation","probe","tx_local_abort_ready=ENABLE_LOCAL_TX_ABORT&&status_slot","tx_local_abort_ready=ENABLE_LOCAL_TX_ABORT&&TX_ENABLED&&!rst&&!accept&&!frame_owned&&!tx_owned"),
    ("abort bypasses RX lease","probe","tx_local_abort_ready=ENABLE_LOCAL_TX_ABORT&&status_slot","tx_local_abort_ready=ENABLE_LOCAL_TX_ABORT&&TX_ENABLED&&!rst&&!accept&&!tx_reserved&&!tx_owned"),
    ("no accepted-edge cancellation","probe","tx_cancel_now=tx_local_abort_accepted||","tx_cancel_now="),
    ("false success status","probe","tx_pending<=0;tx_armed<=0;tsr<=8'h08;isr[3]<=1;\n            end\n            if(tx_complete_accepted)","tx_pending<=0;tx_armed<=0;tsr<=8'h01;isr[1]<=1;\n            end\n            if(tx_complete_accepted)"),
)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_tx_frontend.sv")
    parser.add_argument("--probe",type=Path,default=ROOT/"Hardware/atlas_ne2000_probe.sv")
    parser.add_argument("--mutations",action="store_true")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        out=str(Path(d)/"tx")
        def run(frontend,probe,negative=False):
            subprocess.run(cc+["-g2012","-s","tb_ne2000_tx_lifecycle","-o",out,str(frontend),str(probe),
              *[str(ROOT/"Hardware"/x) for x in ("atlas_ne2000_tx_plan.sv","atlas_ne2000_tx_snapshot.sv","tb_ne2000_tx_lifecycle.sv")]],check=True)
            result=subprocess.run(vv+[out],capture_output=True,text=True,timeout=60)
            if negative:
                assert result.returncode!=0 and "FATAL:" in result.stdout and "check " in result.stdout,result.stdout+result.stderr
                print(result.stdout.splitlines()[0])
            else:
                print(result.stdout,end="");result.check_returncode()
        run(args.source,args.probe)
        if args.mutations:
            for name,which,old,new in MUTANTS:
                source=args.source if which=="frontend" else args.probe
                original=source.read_text()
                assert original.count(old)==1,(name,old)
                mutant=Path(d)/"mutant.sv";mutant.write_text(original.replace(old,new))
                print("Reject",name)
                run(mutant if which=="frontend" else args.source,mutant if which=="probe" else args.probe,True)
            print(f"PASS {len(MUTANTS)} deliberate RTL regressions rejected")
if __name__=="__main__":main()

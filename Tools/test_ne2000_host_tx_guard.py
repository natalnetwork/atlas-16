#!/usr/bin/env python3
"""Actual session guard + host TX bridge against a controlled NIC peer."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
    "truncated_ticket":("msg_ticket==ticket_q","msg_ticket[31:0]==ticket_q[31:0]"),
    "truncated_index":("msg_index==pos","msg_index[10:0]==pos[10:0]"),
    "wrong_session":("session_match&&msg_session==session_q","1'b1"),
    "early_release":("state==RELEASE&&\n                       msg_op==1","capture_state&&\n                       msg_op==1"),
    "early_complete":("state==COMPLETE&&msg_op==2","msg_op==2"),
    "ignore_drain":("state==IDLE&&peer_drained","state==IDLE"),
    "ignore_read_error":("if(peer_read_error)state<=FAULT;","if(1'b0)state<=FAULT;"),
    "ignore_length":("peer_length>=60&&peer_length<=1514","1'b1"),
    "leaked_byte":("byte_valid=current&&state==HELD_BYTE","byte_valid=state==HELD_BYTE"),
    "wrong_status":("peer_complete_ok=complete_offer?msg_ok:1'b0","peer_complete_ok=complete_offer?1'b1:1'b0"),
    "skip_byte_ack":("byte_valid&&byte_ready","byte_valid"),
    "wrong_snapshot_identity":("peer_ticket!=0&&peer_result_ticket==peer_ticket&&peer_result==1","peer_ticket!=0&&peer_result==1"),
    "ready_is_accept":("(complete_offer&&peer_complete_accepted)","(complete_offer&&peer_complete_ready)"),
    "ignore_cancel":("peer_pending&&!peer_cancel&&peer_ticket==ticket_q","peer_pending&&peer_ticket==ticket_q"),
}

def compile_and_run(cc,vv,source,path,expected_fail=False):
    out=str(path/"bridge")
    subprocess.run(cc+["-g2012","-s","tb_ne2000_host_tx_guard","-o",out,str(source),
      str(ROOT/"Hardware/atlas_ne2000_session_guard.sv"),str(ROOT/"Hardware/tb_ne2000_host_tx_guard.sv")],check=True)
    run=subprocess.run(vv+[out],capture_output=True,text=True,timeout=60)
    if expected_fail:
        if run.returncode==0 or "FATAL:" not in run.stdout or "check " not in run.stdout:
            raise AssertionError(f"mutation not caught by assertion: {run.stdout} {run.stderr}")
        return run.stdout.splitlines()[0]
    print(run.stdout,end="")
    if run.returncode:raise RuntimeError(run.stderr or "RTL test failed")

def check_shape(yosys,source,path):
    out=path/"shape.json"
    subprocess.run([yosys,"-Q","-T","-q","-p",
        f'read_verilog -sv "{source.resolve()}"; hierarchy -top atlas_ne2000_host_tx_guard; '
        f'proc; opt; check -assert; write_json "{out}"'],check=True,cwd=ROOT)
    cells=json.loads(out.read_text())["modules"]["atlas_ne2000_host_tx_guard"]["cells"]
    widths=[]
    for c in cells.values():
        typ=c["type"]
        if "latch" in typ or typ.startswith("$mem"):raise AssertionError(f"unexpected storage {typ}")
        if "dff" in typ:
            if typ not in ("$dff","$dffe","$sdff","$sdffe","$sdffce"):
                raise AssertionError(f"unexpected asynchronous FF {typ}")
            widths.append(int(c["parameters"]["WIDTH"],2))
    assert sorted(widths)==[3,8,16,16,64,64],widths
    print(f"PASS generic TX fence: {sum(widths)} synchronous bits, no latch or RAM")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_host_tx_guard.sv")
    parser.add_argument("--mutations",action="store_true")
    parser.add_argument("--yosys",help="optional generic storage check")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        compile_and_run(cc,vv,args.source,path)
        if args.yosys:check_shape(args.yosys,args.source,path)
        if args.mutations:
            original=args.source.read_text()
            for name,(old,new) in MUTANTS.items():
                if original.count(old)!=1:raise ValueError(f"{name}: ambiguous mutation")
                mutant=path/(name+".sv")
                mutant.write_text(original.replace(old,new))
                reason=compile_and_run(cc,vv,mutant,path,expected_fail=True)
                print("REJECTED",name,reason)
            print(f"PASS {len(MUTANTS)} deliberate RTL regressions rejected")
if __name__=="__main__":main()

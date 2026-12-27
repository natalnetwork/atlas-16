#!/usr/bin/env python3
"""Actual session guard + host RX bridge against a controlled NIC peer."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
    "allow_replayed_sequence":("msg_sequence>high_water","msg_sequence>=high_water"),
    "sequence_truncated":("msg_sequence==sequence_q","msg_sequence[31:0]==sequence_q[31:0]"),
    "index_truncated":("msg_index==pos","msg_index[10:0]==pos[10:0]"),
    "ignore_index":("msg_index==pos&&msg_last==final_index","msg_last==final_index"),
    "ignore_last":("msg_index==pos&&msg_last==final_index","msg_index==pos"),
    "forward_final_early":("end else if(final_index)begin\n                            msg_ready=1;msg_accepted=1;",
                           "end else if(final_index)begin nic_byte_valid=1;nic_byte_last=1;nic_byte_data=msg_data;\n                            msg_ready=1;msg_accepted=1;"),
    "early_commit":("COMMIT_OP:begin end // early commit backpressured","COMMIT_OP:begin msg_ready=1;msg_accepted=1;end"),
    "drop_actual_result_priority":("if(!rst&&!nic_done_valid)begin","if(!rst)begin"),
    "drop_internal_drain":("nic_done_ready=!rst&&owns_nic","nic_done_ready=!rst&&owns_nic&&session_active"),
    "no_revoke_abort":("if((state==STREAM||state==HELD)&&!live)nic_abort=1;","if(1'b0)nic_abort=1;"),
    "abort_after_commit":("if((state==STREAM||state==HELD)&&!live)nic_abort=1;",
                          "if((state==STREAM||state==HELD||state==WAIT_DONE)&&!live)nic_abort=1;"),
    "forget_replay_history":("RESULT:if(msg_accepted&&msg_op==ACK_OP)state<=IDLE;",
                             "RESULT:if(msg_accepted&&msg_op==ACK_OP)begin state<=IDLE;high_water<=0;end"),
    "fail_new_session_reset":("if(session_open&&drained)high_water<=0;","if(1'b0)high_water<=0;"),
    "fabricated_result":("code_q<=nic_done_result;state<=RESULT;","code_q<=4'd7;state<=RESULT;"),
    "wrong_cause":("reason_q<=2;state<=WAIT_DONE;","reason_q<=0;state<=WAIT_DONE;"),
    "leaked_result":("result_valid=!rst&&state==RESULT&&live","result_valid=!rst&&state==RESULT"),
}

def compile_and_run(cc,vv,source,path,expected_fail=False):
    out=str(path/"bridge")
    subprocess.run(cc+["-g2012","-s","tb_ne2000_host_rx_guard","-o",out,str(source),
      str(ROOT/"Hardware/atlas_ne2000_session_guard.sv"),str(ROOT/"Hardware/tb_ne2000_host_rx_guard.sv")],check=True)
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
        f'read_verilog -sv "{source.resolve()}"; hierarchy -top atlas_ne2000_host_rx_guard; '
        f'proc; opt; check -assert; write_json "{out}"'],check=True,cwd=ROOT)
    cells=json.loads(out.read_text())["modules"]["atlas_ne2000_host_rx_guard"]["cells"]
    widths=[]
    for c in cells.values():
        typ=c["type"]
        if "latch" in typ or typ.startswith("$mem"):raise AssertionError(f"unexpected storage {typ}")
        if "dff" in typ:
            if typ not in ("$dff","$dffe","$sdff","$sdffe","$sdffce"):
                raise AssertionError(f"unexpected asynchronous FF {typ}")
            widths.append(int(c["parameters"]["WIDTH"],2))
    assert sorted(widths)==[2,3,4,8,16,16,64,64,64],widths
    print(f"PASS generic RX fence: {sum(widths)} synchronous bits including one held data byte, no latch or RAM")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_host_rx_guard.sv")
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

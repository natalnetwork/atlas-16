#!/usr/bin/env python3
"""Actual guest TXP, session, immutable capture, terminal and drain."""
import argparse,json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"Hardware"
MUTANTS={
    "admit_without_session":(".host_admit(active)",".host_admit(1'b1)"),
    "open_without_drain":(".local_drained(drained)",".local_drained(1'b1)"),
    "open_without_peer_proof":(".peer_reset_confirmed(peer_reset_confirmed)",".peer_reset_confirmed(1'b1)"),
    "pending_is_snapshot":(".peer_pending(host_pending)",".peer_pending(result_valid)"),
    "ticket_is_snapshot_ticket":(".peer_ticket(host_ticket)",".peer_ticket(result_ticket)"),
    "wrong_read_index":(".read_index(read_index)",".read_index(16'b0)"),
    "discard_release":(".result_ready(result_ready)",".result_ready(1'b0)"),
    "wrong_terminal_status":(".complete_ok(complete_ok)",".complete_ok(!complete_ok)"),
    "truncate_abort_ticket":(".host_abort_ticket(host_abort_ticket)",".host_abort_ticket({32'b0,host_abort_ticket[31:0]})"),
}
def run(cc,vv,source,probe,path,negative=False):
    out=str(path/"tx")
    subprocess.run(cc+["-g2012","-s","tb_ne2000_host_tx_frontend","-o",out,str(source),str(probe),
      *[str(HW/x) for x in ("atlas_ne2000_tx_frontend.sv","atlas_ne2000_session_guard.sv","atlas_ne2000_host_tx_guard.sv",
                            "atlas_ne2000_tx_plan.sv","atlas_ne2000_tx_snapshot.sv","tb_ne2000_host_tx_frontend.sv")]],check=True)
    result=subprocess.run(vv+[out],capture_output=True,text=True,timeout=60)
    if negative:
        assert result.returncode!=0 and "FATAL:" in result.stdout and "check " in result.stdout,result.stdout+result.stderr
        print(result.stdout.splitlines()[0])
    else:
        print(result.stdout,end="");result.check_returncode()

def shape(yosys,source,probe,path,guard=HW/"atlas_ne2000_host_tx_guard.sv",negative=False):
    out=path/"shape.json"
    files=(source,probe,guard,*[HW/x for x in ("atlas_ne2000_tx_frontend.sv","atlas_ne2000_session_guard.sv",
                                              "atlas_ne2000_tx_plan.sv","atlas_ne2000_tx_snapshot.sv")])
    command="read_verilog -sv "+" ".join(f'"{p.resolve()}"' for p in files)+"; "
    command+="hierarchy -check -top atlas_ne2000_host_tx_frontend; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; "
    command+=f'write_json "{out}"'
    result=subprocess.run([yosys,"-Q","-T","-q","-p",command],capture_output=True,text=True,timeout=90)
    if negative:
        assert result.returncode!=0 and "logic loop" in result.stderr,result.stdout+result.stderr
        print("PASS deliberate snapshot-to-completion feedback rejected by flattened structural gate")
        return
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)
    cells=json.loads(out.read_text())["modules"]["atlas_ne2000_host_tx_frontend"]["cells"]
    assert not any("latch" in c["type"] for c in cells.values())
    packet={}
    for name,c in cells.items():
        if c["type"]!="$mem_v2":continue
        p=c["parameters"];size=int(p["SIZE"],2)
        if size<=16:continue
        actual={k:int(p[k],2) for k in ("WIDTH","SIZE","RD_PORTS","WR_PORTS","RD_CLK_ENABLE","WR_CLK_ENABLE")}
        assert actual=={"WIDTH":8,"SIZE":size,"RD_PORTS":1,"WR_PORTS":1,"RD_CLK_ENABLE":1,"WR_CLK_ENABLE":1},actual
        assert set(p["INIT"])=={"x"}
        packet[name.split(".")[-1]]=size
    assert packet=={"ram_lo":8192,"ram_hi":8192,"payload":1514},packet
    print("PASS flattened real TX session: zero SCCs/latches, two 8192x8 packet lanes and one 1514x8 stage")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=HW/"atlas_ne2000_host_tx_frontend.sv")
    parser.add_argument("--probe",type=Path,default=HW/"atlas_ne2000_probe.sv")
    parser.add_argument("--mutations",action="store_true")
    parser.add_argument("--yosys",help="flatten and check for combinational loops/packet RAM")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);run(cc,vv,args.source,args.probe,path)
        if args.yosys:shape(args.yosys,args.source,args.probe,path)
        if args.mutations:
            original=args.source.read_text()
            for name,(old,new) in MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mutant=path/(name+".sv");mutant.write_text(original.replace(old,new))
                print("Reject",name)
                run(cc,vv,mutant,args.probe,path,True)
            if args.yosys:
                guard=HW/"atlas_ne2000_host_tx_guard.sv"
                text=guard.read_text()
                old="state==COMPLETE&&msg_op==2;"
                assert text.count(old)==1
                mutant=path/"loop_guard.sv";mutant.write_text(text.replace(old,"state==COMPLETE&&msg_op==2&&snapshot_owned;"))
                shape(args.yosys,args.source,args.probe,path,mutant,True)
            print(f"PASS {len(MUTANTS)} deliberate wiring regressions rejected")
if __name__=="__main__":main()

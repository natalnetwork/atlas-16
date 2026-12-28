#!/usr/bin/env python3
"""Synchronous one-slot envelope and a controlled five-lane peer."""
import argparse, json, shutil, subprocess, tempfile
from pathlib import Path
HW = Path(__file__).resolve().parents[1] / "Hardware"
MUTANTS = {
    "broadcast": ("state==OFFER&&lane_q==3'(i)", "state==OFFER"),
    "accept_early_response": ("state==WAIT&&lane_q==3'(i)", "(state==WAIT||state==OFFER)&&lane_q==3'(i)"),
    "accept_other_response": ("state==WAIT&&lane_q==3'(i)", "state==WAIT"),
    "ignore_high_session": ("p_rs[j*64+:64]==session_q", "p_rs[j*64+:32]==session_q[31:0]"),
    "ignore_high_token": ("p_rt[j*64+:64]==token_q", "p_rt[j*64+:32]==token_q[31:0]"),
    "ignore_opcode": ("p_ro[j*3+:3]==op_q[2:0]", "1'b1"),
    "ignore_epoch": ("req_session==installed&&req_token!=0", "req_token!=0"),
    "zero_token": ("req_session==installed&&req_token!=0", "req_session==installed"),
    "lookup_wrong_token": ("result_token[j*64+:64]==req_token", "result_token[j*64+:32]==req_token[31:0]"),
    "leak_nonread_data": ("p_ok[j]&&j>=2&&op_q==1?", "p_ok[j]&&j>=2?"),
    "drop_fault": ("state<=fault_q?FAULT:IDLE", "begin state<=IDLE;fault_q<=0;end"),
    "early_drain": ("assign drained=!rst&&state==IDLE&&!fault_q;", "assign drained=!rst;"),
    "truncated_index": ("index_q<=req_index;", "index_q<={8'b0,req_index[7:0]};"),
}
def run(cc, vv, source, path, negative=False):
    out=path/"envelope"
    subprocess.run(cc+["-g2012","-s","tb_ne2000_host_envelope","-o",str(out),str(source),
                       str(HW/"tb_ne2000_host_envelope.sv")],check=True)
    r=subprocess.run(vv+[str(out)],text=True,capture_output=True,timeout=20)
    if negative:
        assert r.returncode and "FATAL:" in r.stdout and "check " in r.stdout, r.stdout+r.stderr
        print(r.stdout.splitlines()[0])
    else:
        print(r.stdout,end="");r.check_returncode()
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--yosys")
    parser.add_argument("--mutations",action="store_true")
    args=parser.parse_args()
    if args.iverilog_root:
        tools=args.iverilog_root.resolve();lib=tools/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tools/"bin/iverilog"),"-B",str(lib)]
        vv=[str(tools/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    source=HW/"atlas_ne2000_host_envelope.sv"
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        run(cc,vv,source,path)
        if args.mutations:
            original=source.read_text()
            for name,(old,new) in MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mut=path/(name+".sv");mut.write_text(original.replace(old,new))
                print("Reject",name);run(cc,vv,mut,path,True)
            print(f"PASS {len(MUTANTS)} deliberate envelope defects rejected")
        if args.yosys:
            out=path/"shape.json"
            cmd=(f'read_verilog -sv "{source}"; hierarchy -check -top atlas_ne2000_host_envelope; '
                 'proc; opt; memory -nomap; opt; check -assert; scc -expect 0; '
                 f'write_json "{out}"')
            subprocess.run([args.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=60)
            cells=json.loads(out.read_text())["modules"]["atlas_ne2000_host_envelope"]["cells"]
            assert not any("latch" in c["type"] or "mem" in c["type"] or "adff" in c["type"] for c in cells.values())
            ff=sum(int(c["parameters"]["WIDTH"],2) for c in cells.values() if "dff" in c["type"])
            assert 0<ff<=290,ff
            print(f"PASS generic envelope: {ff} synchronous FF bits, no RAM/latch/SCC")
if __name__=="__main__":main()

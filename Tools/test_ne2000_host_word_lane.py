#!/usr/bin/env python3
"""Actual word-lane/session RTL, independent envelope data and structural gates."""
import argparse,json,shutil,subprocess,tempfile
from pathlib import Path
HW=Path(__file__).resolve().parents[1]/"Hardware"
MUTANTS={
    "permit_wrong_session":("wire same_session=req_session==epoch;","wire same_session=1'b1;"),
    "truncate_token":("req_token==token_q;","req_token[31:0]==token_q[31:0];"),
    "replay_begin":("req_token>high_water","req_token!=0"),
    "alias_word_index":("req_index==16'(w)","req_index[7:0]==8'(w)"),
    "duplicate_write":("&&!written[w]",""),
    "incomplete_submit":("&&(&written)&&pad_ok","&&pad_ok"),
    "ignore_padding":("&&(&written)&&pad_ok","&&(&written)"),
    "consume_early_ack":("req_op==ACK_OP&&state==RESULT","req_op==ACK_OP&&(state==RESULT||state==OFFER)"),
    "ready_is_verdict":("if(peer_accepted^peer_rejected)","if(peer_ready)"),
    "unsafe_response_overwrite":("assign req_ready=live&&!rsp_pending;","assign req_ready=live;"),
    "unsafe_offer_revoke":("assign offer_valid=live&&state==OFFER;","assign offer_valid=!rst&&state==OFFER;"),
}
def run(cc,vv,source,width,path,negative=False):
    out=path/"lane"
    subprocess.run(cc+["-g2012","-s","tb_ne2000_host_word_lane",
                       "-P",f"tb_ne2000_host_word_lane.WIDTH={width}","-o",str(out),
                       str(source),str(HW/"atlas_ne2000_session_guard.sv"),
                       str(HW/"tb_ne2000_host_word_lane.sv")],check=True)
    r=subprocess.run(vv+[str(out)],capture_output=True,text=True,timeout=60)
    if negative:
        assert r.returncode!=0 and "FATAL:" in r.stdout and "check " in r.stdout,r.stdout+r.stderr
        print(r.stdout.splitlines()[0])
    else:
        print(r.stdout,end="");r.check_returncode()
def shape(yosys,source,width,path):
    out=path/"shape.json"
    cmd=f'read_verilog -sv "{source.resolve()}"; chparam -set PAYLOAD_BITS {width} atlas_ne2000_host_word_lane; '
    cmd+='hierarchy -check -top atlas_ne2000_host_word_lane; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; '
    cmd+=f'write_json "{out}"'
    r=subprocess.run([yosys,"-Q","-T","-q","-p",cmd],capture_output=True,text=True,timeout=60)
    if r.returncode:raise RuntimeError(r.stdout+r.stderr)
    cells=json.loads(out.read_text())["modules"]["atlas_ne2000_host_word_lane"]["cells"]
    assert not any("latch" in c["type"] or "mem" in c["type"] or "adff" in c["type"] for c in cells.values())
    ff=sum(int(c["parameters"]["WIDTH"],2) for c in cells.values() if "dff" in c["type"])
    # Session + history + token + response echoes, bounded staged words and flags.
    assert 0<ff<=5*64+((width+31)//32)*33+16,ff
    print(f"PASS generic word lane {width} bits: {ff} synchronous FF bits, no RAM/latch/SCC")
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=HW/"atlas_ne2000_host_word_lane.sv")
    parser.add_argument("--yosys")
    parser.add_argument("--mutations",action="store_true")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        for width in (108,83,64):
            run(cc,vv,args.source,width,path)
            if args.yosys:shape(args.yosys,args.source,width,path)
        if args.mutations:
            original=args.source.read_text()
            for name,(old,new) in MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mutant=path/(name+".sv");mutant.write_text(original.replace(old,new))
                print("Reject",name);run(cc,vv,mutant,108,path,True)
            print(f"PASS {len(MUTANTS)} deliberate word-lane regressions rejected")
if __name__=="__main__":main()

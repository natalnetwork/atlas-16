#!/usr/bin/env python3
"""Actual output view lane, real session guard and controlled typed source."""
import argparse,json,shutil,subprocess,tempfile
from pathlib import Path
HW=Path(__file__).resolve().parents[1]/"Hardware"
# Width/consume select the actual intended source profile for each mutant.
MUTANTS={
    "wrong_request_session":("wire same_session=req_session==epoch;","wire same_session=1'b1;",88,1),
    "truncated_view_token":("req_token==token_q;","req_token[31:0]==token_q[31:0];",88,1),
    "replayed_acquire":("req_token>high_water","req_token!=0",88,1),
    "ignore_source_valid":("source_valid&&source_session==epoch","source_session==epoch",88,1),
    "ignore_source_session":("source_valid&&source_session==epoch","source_valid",88,1),
    "compare_low_source_bits":("source_payload==payload_q","source_payload[31:0]==payload_q[31:0]",88,1),
    "compare_ticket_only":("source_payload==payload_q","source_payload[63:0]==payload_q[63:0]",88,1),
    "resurrect_stale":("if(state==HELD&&!source_exact)state<=STALE;","if(state==HELD&&!source_exact)state<=HELD;",88,1),
    "aliased_word_index":("req_index==16'(w)","req_index[7:0]==8'(w)",88,1),
    "incomplete_release":("&&same_key&&(&read_mask)","&&same_key",88,1),
    "consume_on_discard":("op_ok&&req_op==RELEASE_OP;","op_ok&&(req_op==RELEASE_OP||req_op==DISCARD_OP);",88,1),
    "consume_passive_view":("if(CONSUME_ON_RELEASE)","if(1)",70,0),
    "overwrite_response":("assign req_ready=live&&!rsp_pending;","assign req_ready=live;",88,1),
    "consume_revoked":("assign source_consume=request_fire&&op_ok&&req_op==RELEASE_OP","assign source_consume=req_valid&&state==HELD&&same_key&&(&read_mask)&&source_exact&&req_op==RELEASE_OP",88,1),
}
def run(cc,vv,source,width,consume,path,negative=False):
    out=path/"view"
    subprocess.run(cc+["-g2012","-s","tb_ne2000_host_view_lane",
                       "-P",f"tb_ne2000_host_view_lane.WIDTH={width}","-P",f"tb_ne2000_host_view_lane.CONSUME={consume}",
                       "-o",str(out),str(source),str(HW/"atlas_ne2000_session_guard.sv"),
                       str(HW/"tb_ne2000_host_view_lane.sv")],check=True)
    r=subprocess.run(vv+[str(out)],capture_output=True,text=True,timeout=60)
    if negative:
        assert r.returncode!=0 and "FATAL:" in r.stdout and "check " in r.stdout,r.stdout+r.stderr
        print(r.stdout.splitlines()[0])
    else:
        print(r.stdout,end="");r.check_returncode()
def shape(yosys,source,width,consume,path):
    out=path/"shape.json"
    cmd=f'read_verilog -sv "{source.resolve()}"; chparam -set PAYLOAD_BITS {width} -set CONSUME_ON_RELEASE {consume} atlas_ne2000_host_view_lane; '
    cmd+='hierarchy -check -top atlas_ne2000_host_view_lane; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; '
    cmd+=f'write_json "{out}"'
    r=subprocess.run([yosys,"-Q","-T","-q","-p",cmd],capture_output=True,text=True,timeout=60)
    if r.returncode:raise RuntimeError(r.stdout+r.stderr)
    design=json.loads(out.read_text())["modules"]["atlas_ne2000_host_view_lane"]
    cells=design["cells"]
    assert not any("latch" in c["type"] or "mem" in c["type"] or "adff" in c["type"] for c in cells.values())
    ff=sum(int(c["parameters"]["WIDTH"],2) for c in cells.values() if "dff" in c["type"])
    assert 0<ff<=5*64+width+32+(width+31)//32+16,ff
    if not consume:assert design["ports"]["source_consume"]["bits"]==["0"],design["ports"]["source_consume"]
    print(f"PASS generic view lane {width} bits consume={consume}: {ff} synchronous FF bits, no RAM/latch/SCC")
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=HW/"atlas_ne2000_host_view_lane.sv")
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
        for width,consume in ((70,0),(80,0),(88,1)):
            run(cc,vv,args.source,width,consume,path)
            if args.yosys:shape(args.yosys,args.source,width,consume,path)
        if args.mutations:
            original=args.source.read_text()
            for name,(old,new,width,consume) in MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mutant=path/(name+".sv");mutant.write_text(original.replace(old,new))
                print("Reject",name);run(cc,vv,mutant,width,consume,path,True)
            print(f"PASS {len(MUTANTS)} deliberate view-lane regressions rejected")
if __name__=="__main__":main()

#!/usr/bin/env python3
"""Independent cycle reference and adversarial session guard RTL vectors."""
import argparse
import json
from pathlib import Path
import random
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
MAX=(1<<64)-1

def generate(path):
    rows=[]
    # Distinct lifecycle state (None == inactive), persistent high-water
    # within this hardware lifetime, and one-shot administrative offer.
    current=None
    last=0
    arm=False
    def cycle(reset=0,close=0,drained=1,peer=1,valid=0,propose=0,
              rx=0,tx=0,complete=0):
        nonlocal current,last,arm
        visible=current if not (reset or close) else None
        ready=not(reset or close) and current is None and arm and drained and peer
        accept=ready and valid and propose>last
        reject=ready and valid and not accept
        row=(reset,close,drained,peer,valid,propose,rx,tx,complete,
             ready,accept,reject,visible is not None,visible or 0,
             visible is not None and rx==visible,
             visible is not None and tx==visible,
             visible is not None and complete==visible)
        rows.append(" ".join(f"{int(x):x}" for x in row))
        if reset:
            current=None;last=0;arm=False
        elif close:
            current=None;arm=False
        elif current is None:
            if ready and valid:
                arm=False
                if accept:current=propose;last=propose
            elif not valid:
                arm=True
    # Reset begins closed even with pending offer. Held request cannot
    # reactivate until low observed. Proofs must both be true at acceptance.
    cycle(reset=1,valid=1,propose=1,rx=1,tx=1,complete=1)
    for _ in range(3):cycle(valid=1,propose=1,rx=1,tx=1,complete=1)
    cycle(valid=0)
    cycle(drained=0,valid=1,propose=1,rx=1)
    cycle(peer=0,valid=1,propose=1,tx=1)
    cycle(drained=0,peer=0,valid=1,propose=1,complete=1)
    cycle(valid=1,propose=1,rx=1,tx=1,complete=1) # open edge not live
    cycle(valid=1,propose=2,rx=1,tx=1,complete=1)
    cycle(valid=0,rx=1<<32|1,tx=1<<63|1,complete=1)
    cycle(drained=0,peer=0,rx=1,tx=1,complete=1) # proofs are opening evidence
    cycle(close=1,valid=1,propose=2,rx=1,tx=1,complete=1)
    for _ in range(3):cycle(valid=1,propose=2,rx=1,tx=1,complete=1)
    cycle(valid=0)
    cycle(valid=1,propose=1) # reuse rejected
    cycle(valid=1,propose=2) # held rejected offer cannot change into accept
    cycle(valid=0);cycle(valid=1,propose=0)
    cycle(valid=0);cycle(valid=1,propose=0x8000000000000001)
    cycle(rx=1,tx=0x8000000000000001,complete=1)
    cycle(close=1,rx=0x8000000000000001,tx=0x8000000000000001,complete=0x8000000000000001)
    cycle(valid=0);cycle(valid=1,propose=0x7fffffffffffffff)
    cycle(valid=0);cycle(valid=1,propose=MAX)
    cycle(rx=MAX,tx=MAX^1,complete=MAX^0x100000000)
    cycle(close=1);cycle(valid=0);cycle(valid=1,propose=MAX)
    cycle(valid=0);cycle(valid=1,propose=1);cycle(valid=0)
    cycle(reset=1,valid=1,propose=2);cycle(valid=0);cycle(valid=1,propose=1)
    cycle(rx=1,tx=1,complete=1)
    # Exhaustively visit a 4-bit-sized ascending sequence on the actual
    # 64-bit implementation; test all stale IDs at each open boundary.
    cycle(reset=1)
    for new in range(1,16):
        for stale in range(new):
            cycle(valid=0);cycle(valid=1,propose=stale)
        cycle(valid=0);cycle(valid=1,propose=new,rx=new,tx=new,complete=new)
        for test in range(16):
            cycle(rx=test,tx=test,complete=test)
        cycle(close=1,valid=1,propose=new+1,rx=new,tx=new,complete=new)
    rng=random.Random(0x839062b1)
    for _ in range(30000):
        close=rng.randrange(9)==0;reset=rng.randrange(83)==0
        drained=rng.randrange(4)!=0;peer=rng.randrange(4)!=0
        valid=rng.randrange(3)!=0
        now=current or 0
        candidates=(0,last,min(MAX,last+1),max(0,last-1),rng.getrandbits(64),MAX,
                    rng.getrandbits(16),rng.getrandbits(32))
        def probe():
            return rng.choice((now,now,now^1,now^(1<<32),now^(1<<63),rng.getrandbits(64),0))
        cycle(reset,close,drained,peer,valid,rng.choice(candidates),probe(),probe(),probe())
    path.write_text("\n".join(rows)+"\n")
    return len(rows)


def check_teaching_comparator():
    # Literal bit-by-bit equation in textbook section 18.3.5,
    # independent of the actual RTL's unsigned > and == operators.
    rng=random.Random(0x64c0)
    cases=[(4,a,b) for a in range(16) for b in range(16)]
    cases += [(64,rng.getrandbits(64),rng.getrandbits(64)) for _ in range(4096)]
    for width,a,b in cases:
        gt=0;eq=1
        for bit in range(width):
            aa=(a>>bit)&1;bb=(b>>bit)&1
            same=1^(aa^bb)
            gt=(aa&(1^bb))|(same & gt)
            eq&=same
        assert (gt,eq)==(a>b,a==b),(width,a,b)
    print(f"PASS textbook bit equations {len(cases)} independent unsigned/equality comparisons")

MUTANTS={
    "allow_reuse":("open_session>high_water","open_session>=high_water"),
    "truncate_open":("open_session>high_water","open_session[31:0]>high_water[31:0]"),
    "truncate_rx":("rx_session==high_water","rx_session[31:0]==high_water[31:0]"),
    "truncate_tx":("tx_session==high_water","tx_session[31:0]==high_water[31:0]"),
    "truncate_completion":("completion_session==high_water","completion_session[31:0]==high_water[31:0]"),
    "ignore_drain":("armed&&local_drained&&peer_reset_confirmed","armed&&peer_reset_confirmed"),
    "ignore_peer":("armed&&local_drained&&peer_reset_confirmed","armed&&local_drained"),
    "unarmed_open":("!active_q&&armed&&local_drained","!active_q&&local_drained"),
    "late_revoke":("active_q&&!rst&&!quiesce","active_q&&!rst"),
    "late_reset":("active_q&&!rst&&!quiesce","active_q&&!quiesce"),
    "forget_history":("active_q<=0;armed<=0; // high-water","active_q<=0;armed<=0;high_water<=0; // high-water"),
    "leak_identity":("active?high_water:64'b0","high_water"),
    "sticky_active":("active_q<=0;armed<=0; // high-water","armed<=0; // high-water"),
    "rearm_on_reject":("armed<=0;\n                if(open_accepted)","armed<=!open_accepted;\n                if(open_accepted)"),
}

def compile_and_run(cc,vv,source,path,rows,expected_fail=False):
    subprocess.run(cc+["-g2012","-s","tb_ne2000_session_guard","-o",str(path/"guard"),str(source),
          str(ROOT/"Hardware/tb_ne2000_session_guard.sv")],check=True)
    run=subprocess.run(vv+[str(path/"guard"),f"+vectors={path/'vectors'}",f"+rows={rows}"],
                       capture_output=True,text=True,timeout=60)
    if expected_fail:
        if run.returncode==0 or "FATAL:" not in run.stdout or "cycle " not in run.stdout:
            raise AssertionError(f"mutation was not caught by cycle oracle: {run.stdout} {run.stderr}")
        return run.stdout.splitlines()[0]
    print(run.stdout,end="")
    if run.returncode:raise RuntimeError(run.stderr or "RTL test failed")

def check_shape(yosys,source,path):
    out=path/"shape.json"
    subprocess.run([yosys,"-Q","-T","-q","-p",
        f'read_verilog -sv "{source.resolve()}"; hierarchy -top atlas_ne2000_session_guard; '
        f'proc; opt; check -assert; write_json "{out}"'],check=True,cwd=ROOT)
    cells=json.loads(out.read_text())["modules"]["atlas_ne2000_session_guard"]["cells"]
    storage=0;words=[]
    for c in cells.values():
        typ=c["type"]
        if "latch" in typ or typ.startswith("$mem"):
            raise AssertionError(f"unexpected storage {typ}")
        if "dff" in typ:
            if typ not in ("$dff","$dffe","$sdff","$sdffe","$sdffce"):
                raise AssertionError(f"unexpected asynchronous FF {typ}")
            bits=int(c["parameters"]["WIDTH"],2);storage+=bits;words.append(bits)
    assert storage==66 and sorted(words)==[1,1,64],words
    print("PASS generic session guard: 64-bit high-water plus two synchronous state bits; no latch or RAM")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_session_guard.sv")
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
        path=Path(d);rows=generate(path/"vectors")
        check_teaching_comparator()
        compile_and_run(cc,vv,args.source,path,rows)
        if args.yosys:check_shape(args.yosys,args.source,path)
        if args.mutations:
            original=args.source.read_text()
            for name,(old,new) in MUTANTS.items():
                if original.count(old)!=1:raise ValueError(f"{name}: ambiguous mutation")
                mutant=path/(name+".sv")
                mutant.write_text(original.replace(old,new))
                reason=compile_and_run(cc,vv,mutant,path,rows,expected_fail=True)
                print("REJECTED",name,reason)
            print(f"PASS {len(MUTANTS)} deliberate RTL regressions rejected")
if __name__=="__main__":main()

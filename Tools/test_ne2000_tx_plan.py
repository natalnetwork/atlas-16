#!/usr/bin/env python3
"""Offline TX descriptor planner, independent range/page oracle."""
import argparse
from pathlib import Path
import random
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]

def oracle(st,sp,b,c,tpsr,length):
    # Independent byte interval membership: last actual byte must occupy
    # a TX page, not the first RX page, with no truncation of arithmetic.
    if not (64<st<sp<=128 and st<=b<sp and st<=c<sp):
        return 0,0,0
    if length not in range(60,1515) or tpsr not in range(64,st):
        return 0,0,0
    offset=(tpsr-64)*256
    packet_last=offset+length-1
    if packet_last//256 >= st-64:return 0,0,0
    return 1,16384+offset,length

def generate(path):
    rng=random.Random(0x839026)
    rows=[]
    def add(st,sp,b,c,tx,l):
        a=(st,sp,b,c,tx,l)
        rows.append(a+oracle(*a))
    lengths=(0,1,59,60,61,255,256,257,511,512,513,767,768,769,1023,1024,1025,1279,1280,1281,1513,1514,1515,32768,65535)
    # Every partition size and every encoded TPSR page, including aliases
    # outside the 16 KiB NIC RAM, near exact boundary lengths.
    for st in range(65,128):
        for tx in range(256):
            for l in lengths:add(st,128,st,127,tx,l)
            exact=(st-tx)*256
            for l in (exact-1,exact,exact+1):
                if 0<=l<=65535:add(st,128,st,127,tx,l)
    # Every length in a sufficiently large partition, including overflow
    # that would wrap to a plausible page with a narrow accumulator.
    for l in range(65536):add(0x46,0x50,0x4e,0x46,0x40,l)
    # Complete geometry sweep of each invalid tuple axis; random mixed cases.
    for axis in range(4):
        for val in range(256):
            g=[0x46,0x50,0x4e,0x46];g[axis]=val
            for l in (59,60,1514,1515,65535):add(*g,0x40,l)
    for i in range(20000):
        if i%2:
            st=rng.randrange(65,128);sp=rng.randrange(st+1,129)
            add(st,sp,rng.randrange(st,sp),rng.randrange(st,sp),
                rng.randrange(64,st),rng.randrange(60,1515))
        else:add(*(rng.randrange(256) for _ in range(5)),rng.randrange(65536))
    path.write_text("".join(" ".join(f"{v:x}" for v in x)+"\n" for x in rows))
    return len(rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_tx_plan.sv")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);rows=generate(d/"vectors")
        subprocess.run(cc+["-g2012","-s","tb_ne2000_tx_plan","-o",str(d/"plan"),str(args.source),str(ROOT/"Hardware/tb_ne2000_tx_plan.sv")],check=True)
        subprocess.run(vv+[str(d/"plan"),f"+vectors={d/'vectors'}",f"+rows={rows}"],check=True)
if __name__=="__main__":main()

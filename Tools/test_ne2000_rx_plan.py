#!/usr/bin/env python3
"""Differential RX layout test: independent byte/page walk, no networking."""
import argparse
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
ROOT=Path(__file__).resolve().parents[1]

def oracle(start,stop,boundary,current,length):
    if not (0x40 < start < stop <= 0x80 and start <= boundary < stop and start <= current < stop):
        return (0,0,0,0,0,0)
    if not 60<=length<=1514:
        return (1,0,0,0,0,0)
    # Walk page ownership, including the next header page; no modulo formula.
    page=current
    remaining=length+8
    first=0
    wrapped=False
    while remaining>0:
        if page==boundary:return (2,0,0,0,0,0)
        take=min(remaining,256)
        if not wrapped:first+=take
        remaining-=take
        page+=1
        if page==stop:page=start;wrapped=True
    if page==boundary:return (2,0,0,0,0,0)
    return (3,page,length+4,current<<8,first,length+8-first)

def generate(path):
    rng=random.Random(0x8390)
    lengths=(0,59,60,247,248,249,255,256,503,504,505,759,760,761,1015,1016,1017,1271,1272,1273,1514,1515,65535)
    rows=[]
    def add(st,sp,b,c,l):
        a=(st,sp,b,c,l);rows.append(a+oracle(*a))
    for st,sp in ((0x41,0x42),(0x41,0x43),(0x46,0x50),(0x79,0x80),(0x41,0x80)):
        for b in range(st,sp):
            for c in range(st,sp):
                for l in lengths:add(st,sp,b,c,l)
    for _ in range(25000):
        st=rng.randrange(0x41,0x80);sp=rng.randrange(st+1,0x81)
        add(st,sp,rng.randrange(st,sp),rng.randrange(st,sp),rng.randrange(65536) if _%7==0 else rng.randrange(60,1515))
    for _ in range(10000):
        add(*(rng.randrange(256) for j in range(4)),rng.randrange(65536))
    for st,sp,b,c in ((0x40,0x50,0x41,0x42),(0x41,0x81,0x42,0x43),(0x50,0x50,0x50,0x50),(0x41,0x50,0x50,0x42),(0x41,0x50,0x42,0x40)):
        for l in lengths:add(st,sp,b,c,l)
    path.write_text("".join(" ".join(f"{v:x}" for v in x)+"\n" for x in rows))
    return len(rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_rx_plan.sv")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);rows=generate(d/"vectors")
        subprocess.run(cc+["-g2012","-s","tb_ne2000_rx_plan","-o",str(d/"plan"),str(args.source),str(ROOT/"Hardware/tb_ne2000_rx_plan.sv")],check=True)
        subprocess.run(vv+[str(d/"plan"),f"+vectors={d/'vectors'}",f"+rows={rows}"],check=True)
if __name__=="__main__":main()

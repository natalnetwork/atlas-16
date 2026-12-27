#!/usr/bin/env python3
"""Offline TX snapshot through actual probe packet SRAM/guest DMA."""
import argparse
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
from test_ne2000_tx_plan import oracle

ROOT=Path(__file__).resolve().parents[1]
def generate(path):
    rng=random.Random(0x8390ab)
    rows=[]
    def add(st,sp,b,c,tx,l,flags=0):
        valid,addr,count=oracle(st,sp,b,c,tx,l)
        result=2 if flags&2 else 0 if not valid or flags&1 else 3 if flags&4 else 1
        rows.append((st,sp,b,c,tx,l,flags,result,addr))
    for l in (60,61,255,256,257,511,512,513,1279,1280,1281,1513,1514):
        add(0x46,0x50,0x4e,0x46,0x40,l)
    add(0x46,0x50,0x4e,0x46,0x45,256) # exact end
    add(0x46,0x50,0x4e,0x46,0x45,257) # exceeds partition
    for st,sp,b,c,tx,l in (
        (0x40,0x50,0x49,0x48,0x40,60),(0x46,0x81,0x49,0x48,0x40,60),
        (0x46,0x50,0x40,0x48,0x40,60),(0x46,0x50,0x49,0x50,0x40,60),
        (0x46,0x50,0x49,0x48,0x3f,60),(0x46,0x50,0x49,0x48,0x46,60),
        (0x46,0x50,0x49,0x48,0xff,65535),(0x46,0x50,0x49,0x48,0x40,59),
        (0x46,0x50,0x49,0x48,0x40,1515)):
        add(st,sp,b,c,tx,l)
    for flags in (1,2,4,8,16,32,64):
        add(0x46,0x50,0x4e,0x46,0x41,60,flags)
    for _ in range(10):
        st=rng.randrange(65,128);sp=rng.randrange(st+1,129)
        tx=rng.randrange(64,st)
        add(st,sp,rng.randrange(st,sp),rng.randrange(st,sp),tx,rng.randrange(60,min(1514,(st-tx)*256)+1))
    add(0x46,0x50,0x4e,0x46,0x40,60) # restart
    path.write_text("".join(" ".join(f"{v:x}" for v in x)+"\n" for x in rows))
    return len(rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_tx_snapshot.sv")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);rows=generate(d/"vectors")
        subprocess.run(cc+["-g2012","-s","tb_ne2000_tx_snapshot","-o",str(d/"tx"),str(args.source),
          *[str(ROOT/"Hardware"/x) for x in ("atlas_ne2000_tx_plan.sv","atlas_ne2000_probe.sv","tb_ne2000_tx_snapshot.sv")]],check=True)
        subprocess.run(vv+[str(d/"tx"),f"+vectors={d/'vectors'}",f"+rows={rows}"],check=True)
if __name__=="__main__":main()

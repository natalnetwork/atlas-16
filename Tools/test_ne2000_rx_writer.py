#!/usr/bin/env python3
"""Offline RX writer differential test using actual staging and packet SRAM."""
import argparse
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import zlib
from test_ne2000_rx_plan import oracle

ROOT=Path(__file__).resolve().parents[1]
def generate(path):
    rng=random.Random(0x8390fca)
    rows=[]
    mac=bytes.fromhex("024154160001")
    def add(st,sp,bn,curr,length,flags=0,dest=mac):
        payload=dest+rng.randbytes(length-6)
        plan,next_page,count,_,_,_=oracle(st,sp,bn,curr,length)
        status=0x21 if dest==b"\xff"*6 else 1
        packet=bytes((status,next_page,count&255,count>>8))+payload+zlib.crc32(payload).to_bytes(4,"little")
        if length<60 or flags&16:result=0
        elif dest not in (mac,b"\xff"*6):result=1
        elif flags&2:result=5
        elif flags&1:result=4
        elif plan==0:result=2
        elif plan==2:result=3
        elif flags&136:result=6
        else:assert plan==3;result=7
        if result not in (6,7):packet=b""
        fields=(st,sp,bn,curr,length,result,next_page,status,count,len(packet),flags)
        rows.append(" ".join(f"{n:x}" for n in fields)+"\n"+
                    payload.hex(" ")+"\n"+packet.hex(" ")+"\n")
    for length in (60,61,247,248,249,255,256,504,505,1513,1514):
        add(0x46,0x50,0x4e,0x46,length)
        add(0x46,0x50,0x4c,0x4f,length,dest=b"\xff"*6)
    add(0x46,0x50,0x49,0x48,249) # overflow
    add(0x46,0x50,0x48,0x48,60) # equality boundary
    add(0x40,0x50,0x49,0x48,60) # invalid ring
    add(0x46,0x50,0x4e,0x46,60,flags=1) # stale filter
    add(0x46,0x50,0x4e,0x46,60,flags=2) # admission cancel
    add(0x46,0x50,0x4e,0x46,60,flags=4) # recheck geometry at claim
    add(0x46,0x50,0x4e,0x46,60,flags=8) # backend error after three writes
    add(0x46,0x50,0x4e,0x46,60,dest=bytes.fromhex("024154160002"))
    add(0x79,0x80,0x7e,0x7f,1514,dest=b"\xff"*6) # wrap at physical end
    add(0x46,0x50,0x4e,0x46,59) # malformed descriptor
    add(0x46,0x50,0x4e,0x46,60,flags=16) # premature LAST
    add(0x46,0x50,0x4e,0x46,60,flags=32) # shared reset midwrite
    add(0x46,0x50,0x4e,0x46,61,flags=64) # shared reset held commit
    add(0x46,0x50,0x4e,0x46,60) # restart after reset
    add(0x46,0x50,0x4e,0x46,60,flags=128) # staged read failure
    path.write_text("".join(rows))
    return len(rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_rx_writer.sv")
    parser.add_argument("--publish",action="store_true",help="exercise actual CPU-visible register publication")
    parser.add_argument("--probe",type=Path,default=ROOT/"Hardware/atlas_ne2000_probe.sv")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);rows=generate(d/"vectors")
        bench="tb_ne2000_rx_publish" if args.publish else "tb_ne2000_rx_writer"
        subprocess.run(cc+["-g2012","-s",bench,"-o",str(d/"writer"),str(args.source),str(args.probe),
          *[str(ROOT/"Hardware"/x) for x in ("atlas_ne2000_rx_stage.sv",
          "atlas_ne2000_rx_plan.sv",bench+".sv")]],check=True)
        subprocess.run(vv+[str(d/"writer"),f"+vectors={d/'vectors'}",f"+rows={rows}"],check=True)
        if args.publish:
            for guard in ("tb_ne2000_rx_commit_guard","tb_ne2000_rx_fault_guard"):
                subprocess.run(cc+["-g2012","-s",guard,"-o",str(d/"guard"),str(args.probe),
                                str(ROOT/"Hardware"/(guard+".sv"))],check=True)
                subprocess.run(vv+[str(d/"guard")],check=True)
if __name__=="__main__":main()

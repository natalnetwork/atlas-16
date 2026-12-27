#!/usr/bin/env python3
"""Offline production RX front-end tests: independent packet/geometry vectors."""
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
    rng=random.Random(0x8390c2)
    mac=bytes.fromhex("024154160001")
    rows=[]
    def add(st,sp,bn,cur,length,flags=0,dest=mac):
        payload=dest+rng.randbytes(length-6)
        plan,nxt,count,_,_,_=oracle(st,sp,bn,cur,length)
        status=0x21 if dest==b"\xff"*6 else 1
        packet=bytes((status,nxt,count&255,count>>8))+payload+zlib.crc32(payload).to_bytes(4,"little")
        if flags&256:result=8
        elif flags&(128|4096):result=9
        elif plan==0:result=2
        elif flags&(32|131072):result=5 # observed STOP before lease
        elif flags&8:result=10 # idle source timeout
        elif flags&512:result=0 # explicit abort, no RXE
        elif flags&2:result=5 # active DMA delays any claimant past bound
        elif flags&65536:result=2 # current geometry invalid after admission
        elif length<60 or length>1514 or flags&16:result=0
        elif flags&1:result=4 # stale snapshot, including previously filtered
        elif flags&262144 or dest not in (mac,b"\xff"*6):result=1
        elif plan==2:result=3
        else:assert plan==3;result=7
        if result!=7:packet=b""
        fields=(st,sp,bn,cur,length,result,nxt,status,count,len(packet),flags)
        rows.append(" ".join(f"{n:x}" for n in fields)+"\n"+
                    payload.hex(" ")+"\n"+packet.hex(" ")+"\n")
    for length in (60,61,247,248,249,255,256,504,505,1513,1514):
        add(0x46,0x50,0x4e,0x46,length)
        add(0x46,0x50,0x4c,0x4f,length,dest=b"\xff"*6)
    add(0x79,0x80,0x7e,0x7f,1514,dest=b"\xff"*6)
    add(0x46,0x50,0x49,0x48,249)
    add(0x46,0x50,0x48,0x48,60)
    add(0x40,0x50,0x49,0x48,60)
    add(0x40,0x50,0x49,0x48,59) # invalid ring wins malformed
    add(0x46,0x50,0x4e,0x46,59)
    add(0x46,0x50,0x4e,0x46,1515)
    add(0x46,0x50,0x4e,0x46,60,dest=bytes.fromhex("024154160002"))
    for flag in (1,2,4,8,16,32,64,128,256,512,1024,2048,4096,8192,16384):
        add(0x46,0x50,0x4e,0x46,60,flags=flag)
    add(0x40,0x50,0x4e,0x46,59,flags=256) # stopped > invalid ring/length
    add(0x40,0x50,0x4e,0x46,59,flags=128) # busy > invalid ring/length
    add(0x46,0x50,0x4e,0x46,60) # restart after all cancellations
    add(0x46,0x50,0x4e,0x47,60,flags=32768,dest=b"\xff"*6) # next packet, same ring without reset
    other=bytes.fromhex("024154160002")
    add(0x46,0x50,0x4e,0x46,60,flags=16|2) # malformed claim timeout
    add(0x46,0x50,0x4e,0x46,60,flags=2,dest=other) # filtered claim timeout
    add(0x46,0x50,0x4e,0x46,60,flags=16|2048) # malformed claim recovers
    add(0x46,0x50,0x4e,0x46,60,flags=2048,dest=other) # filtered claim recovers
    add(0x46,0x50,0x4e,0x46,60,flags=8|2) # timeout bypasses claim while DMA active
    add(0x46,0x50,0x4e,0x46,60,flags=512|2) # explicit abort bypasses claim while DMA active
    add(0x46,0x50,0x4e,0x46,60,flags=16|65536) # geometry outranks malformed
    add(0x46,0x50,0x4e,0x46,60,flags=65536,dest=other) # geometry outranks filtered
    add(0x46,0x50,0x4e,0x46,60,flags=65536|1) # geometry outranks stale
    add(0x46,0x50,0x4e,0x46,60,flags=1,dest=other)
    add(0x46,0x50,0x4e,0x46,60,flags=16|1) # malformed before filter identity
    add(0x46,0x50,0x4e,0x46,60,flags=16|2|131072) # STOP after staging
    add(0x46,0x50,0x4e,0x46,60,flags=2|131072,dest=other)
    add(0x46,0x50,0x46,0x46,60,flags=262144) # monitor filter outranks overflow
    add(0x46,0x50,0x46,0x46,59,flags=262144) # malformed even in monitor
    add(0x46,0x50,0x4e,0x46,59,flags=524288) # reset held fault completion
    add(0x46,0x50,0x48,0x48,60,flags=524288) # reset held OVW completion
    add(0x46,0x50,0x4e,0x46,59,flags=2097152) # abort at invalid descriptor is outside active source
    add(0x46,0x50,0x4e,0x46,60,flags=2097152) # abort before source starts cannot cancel valid frame
    # Consecutive real packets and faults, no register reset, sticky ISR
    # includes PRX and OVW before RXE, full SRAM reread between operations.
    add(0x46,0x50,0x4e,0x46,60,flags=1048576,dest=b"\xff"*6)
    add(0x46,0x50,0x48,0x47,60,flags=32768|1048576) # preserve broadcast RSR on OVW
    add(0x46,0x50,0x48,0x47,59,flags=32768|1048576) # clear RSR, preserve PRX/OVW
    add(0x46,0x50,0x4e,0x47,60,flags=32768) # later success, independently ACK previous events
    path.write_text("".join(rows))
    return len(rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_rx_frontend.sv")
    parser.add_argument("--enable-tx",action="store_true",help="exercise same RX suite in combined configuration")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);rows=generate(d/"vectors")
        subprocess.run(cc+["-g2012","-s","tb_ne2000_rx_frontend","-P",f"tb_ne2000_rx_frontend.ENABLE_TX={int(args.enable_tx)}","-o",str(d/"frontend"),str(args.source),
          *[str(ROOT/"Hardware"/x) for x in ("atlas_ne2000_probe.sv","atlas_ne2000_rx_stage.sv",
          "atlas_ne2000_rx_plan.sv","atlas_ne2000_rx_writer.sv","atlas_ne2000_tx_frontend.sv","atlas_ne2000_tx_plan.sv","atlas_ne2000_tx_snapshot.sv","tb_ne2000_rx_frontend.sv")]],check=True)
        subprocess.run(vv+[str(d/"frontend"),f"+vectors={d/'vectors'}",f"+rows={rows}"],check=True)
if __name__=="__main__":main()

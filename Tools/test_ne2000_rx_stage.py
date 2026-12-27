#!/usr/bin/env python3
"""Offline packet staging differential tests; never opens a network socket."""
import argparse
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]

def generate(path):
    rng = random.Random(0x80238390)
    rows = []
    def add(length, mac, ab, monitor, payload, missing_last=False):
        if not 60 <= length <= 1514 or len(payload) != length or missing_last:
            result, status, crc = 0, 0, 0
        else:
            dest = payload[:6]
            is_broadcast = dest == bytes([255])*6
            accepted = not monitor and ((is_broadcast and ab) or
                (not is_broadcast and not dest[0]&1 and dest == mac))
            result = 2 if accepted else 1
            status = (0x21 if is_broadcast else 1) if accepted else 0
            crc = zlib.crc32(payload) if accepted else 0
        fields = (length, int.from_bytes(mac,"big"), ab, monitor, result,
                  status, crc, len(payload), int(missing_last))
        rows.append(" ".join(f"{v:x}" for v in fields)+"\n"+
                    " ".join(f"{v:02x}" for v in payload)+"\n")
    for length in (0,1,59,1515,65535):
        add(length, bytes.fromhex("020102030405"),1,0,b"")
    for length in (60,61,247,248,249,255,256,504,505,1024,1513,1514):
        for i in range(24):
            mac = bytes([rng.randrange(128)*2])+rng.randbytes(5)
            dests = (mac, b"\xff"*6, bytes([mac[0]|1])+mac[1:],
                     mac[:-1]+bytes([mac[-1]^1]), rng.randbytes(6),
                     bytes([mac[0]^2])+mac[1:])
            dest=dests[i%6]
            add(length,mac,(i//6)&1,(i//12)&1,dest+rng.randbytes(length-6))
    for _ in range(120):
        length=rng.randrange(60,1515)
        mac=bytes.fromhex("020102030405")
        add(length,mac,1,0,mac+rng.randbytes(length-6))
    # Truncated or absent LAST; no accepted result or later read.
    mac=bytes.fromhex("020102030405")
    for length in (60,1514):
        for cut in (1,5,6,7,length-1,length):
            payload=(mac+rng.randbytes(length-6))[:cut]
            if cut<length:add(length,mac,1,0,payload)
            else:add(length,mac,1,0,payload,True)
    # Each destination octet matters, including group/PAR equivalence.
    mac=bytes.fromhex("020102030405")
    for octet in range(6):
        dest=bytearray(mac);dest[octet]^=0x80
        add(60,mac,1,0,bytes(dest)+rng.randbytes(54))
    group=bytes.fromhex("030102030405")
    add(60,group,1,0,group+rng.randbytes(54))
    path.write_text("".join(rows))
    return len(rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_rx_stage.sv")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);rows=generate(d/"vectors")
        subprocess.run(cc+["-g2012","-s","tb_ne2000_rx_stage","-o",str(d/"stage"),str(args.source),
                           str(ROOT/"Hardware/tb_ne2000_rx_stage.sv")],check=True)
        subprocess.run(vv+[str(d/"stage"),f"+vectors={d/'vectors'}",f"+rows={rows}"],check=True)
if __name__=="__main__":main()

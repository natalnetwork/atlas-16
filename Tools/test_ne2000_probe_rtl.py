#!/usr/bin/env python3
"""Compare the standalone RTL probe against the independent untimed model."""
import argparse
from pathlib import Path
import random
import shutil
import subprocess
import tempfile

from atlas_ne2000 import NE2000Probe, UnsupportedAccess

ROOT = Path(__file__).resolve().parents[1]
MAC = bytes.fromhex("024154160001")


def generate_vectors(path):
    model = NE2000Probe(MAC)
    rng = random.Random(0x8390)
    rows = []

    def op(port, value=None, word=False):
        write = value is not None
        width = 2 if word else 1
        data = 0 if value is None else value
        error, result = 0, 0
        try:
            if write:
                model.write(port, data, width)
            else:
                result = model.read(port, width)
        except UnsupportedAccess:
            error = 1
        rows.append((int(write), int(word), port, data, error, result, int(model.irq)))

    def descriptor(address, count, direction, words=False, page=0, stop=False):
        op(0, 0x21 if stop else 0x22)
        op(0x0e, 0x49 if words else 0x48)
        op(7, 0x7f)
        for port, value in ((8,address&255),(9,address>>8),(10,count&255),(11,count>>8)):
            op(port,value)
        op(0, (0x08 if direction == "read" else 0x10) |
              (1 if stop else 2) | (page<<6))

    op(0); op(7); op(15,0x7f); op(7,0xff); op(0,0x22); op(7)
    # Read entire duplicated PROM in both widths, including odd byte start.
    for words in (False, True):
        descriptor(0,32,"read",words)
        for _ in range(16 if words else 32):
            op(0x10,word=words)
            op(8); op(9); op(7)
    descriptor(1,1,"read");op(0x10);op(0x10);op(7)
    # Initialize every byte before any SRAM read. Full-word write/read,
    # then all bytes write/read, then words again to check byte masks.
    descriptor(0x4000,0x4000,"write",True)
    for i in range(8192):
        op(0x10, (i*637 ^ (i>>2))&65535, True)
    op(7); op(8); op(9)
    descriptor(0x4000,0x4000,"read",True)
    for _ in range(8192): op(0x10,word=True)
    descriptor(0x4000,0x4000,"write")
    for i in range(16384):
        op(0x10, (i*71 ^ (i>>4))&255)
    descriptor(0x4000,0x4000,"read")
    for _ in range(16384): op(0x10)
    descriptor(0x4000,0x4000,"read",True)
    for _ in range(8192): op(0x10,word=True)
    # Pages and aliases (also reject a word access to byte registers).
    for page in (0,1):
        op(0,0x22|(page<<6))
        for port in range(32):
            if port in (0,16,31): continue
            op(port, rng.randrange(256))
            op(port)
            op(port,word=True)
    for port in (0,7,8,14,16,31):
        op(port,0x100) # invalid high byte: must reject, not truncate
        op(0);op(7);op(8);op(9)
    # Boundary descriptors. The whole command must be rejected before
    # consuming bytes; inspect visible register state and recover by abort.
    for address,count in ((0x3fff,1),(0x7fff,2),(0x7ffe,3),(0xffff,2),
                           (0x1f,2),(0x20,0),(0x8000,0),(0,1),
                           (0x4000,0),(0x4001,2),(0x4000,3),(0x7fff,1)):
        for mode in ("read","write"):
            for words in (False,True):
                descriptor(address,count,mode,words)
                op(7);op(0);op(8);op(9)
                op(16, 0x542a if words else 0x2a, words)
                op(16,word=words)
                op(7);op(8);op(9);op(0,0x22)
    # Busy mutation / bad direction and mask/W1C during a real operation.
    descriptor(0x4020,4,"write",True)
    op(0x10,0x5aa5,True)
    for port,value in ((0,0x12),(0,0x0a),(8,0xff),(9,0x7f),(10,0),(11,0),(14,0x48)):
        op(port,value)
    op(16);op(16,word=True);op(16,0x42);op(7);op(8);op(9)
    op(0x10,0xaa55,True);op(7);op(0xf,0);op(0xf,0x40);op(7,0x40)
    descriptor(0x4020,4,"read",True);op(16,word=True);op(7)
    op(0,0x22);op(8);op(9);op(16,word=True);op(7)
    # Reset-port read clears registers but retains SRAM; verify both.
    op(31);op(31,0x17);op(0);op(7);op(8);op(9)
    descriptor(0x4020,4,"read",True)
    op(16,word=True);op(16,word=True);op(7)
    # Directed valid/invalid programming with varied data and page changes.
    for _ in range(300):
        words=bool(rng.randrange(2))
        address=rng.randrange(0x4000,0x7ff0)
        if words: address &= ~1
        count=rng.randrange(1,7)*(2 if words else 1)
        mode=rng.choice(("read","write"))
        descriptor(address,count,mode,words,page=rng.randrange(2))
        for _ in range(count//(2 if words else 1)):
            if rng.randrange(4)==0:
                op(16,word=not words) # reject wrong width
            op(16,rng.randrange(65536 if words else 256) if mode=="write" else None,words)
        op(0,0x22);op(7);op(8);op(9)
    # Arbitrary port transactions after initialized SRAM. Invalid narrow writes
    # with nonzero upper byte are observable interface errors, not truncated.
    for _ in range(4000):
        port=rng.randrange(32);word=bool(rng.randrange(2))
        value=rng.randrange(65536 if word else 256) if rng.randrange(2) else None
        op(port,value,word)
    op(0,0x22);op(31)
    descriptor(0x4000,0x4000,"read",True)
    for _ in range(8192):op(16,word=True)
    with path.open("w") as f:
        for row in rows:f.write(" ".join(f"{x:x}" for x in row)+"\n")
    return len(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    args=parser.parse_args()
    if args.iverilog_root:
        usr=args.iverilog_root.resolve()
        lib=usr/"lib/x86_64-linux-gnu/ivl"
        cc=[str(usr/"bin/iverilog"),"-B",str(lib)]
        run=[str(usr/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];run=[shutil.which("vvp")]
        if not cc[0] or not run[0]:parser.error("Icarus Verilog required")
    with tempfile.TemporaryDirectory(prefix="atlas-ne2000-rtl-") as tmp:
        tmp=Path(tmp);vec=tmp/"probe.vec";exe=tmp/"probe.vvp"
        count=generate_vectors(vec)
        print(f"Generated {count} independent port transactions",flush=True)
        subprocess.run(cc+["-g2005-sv","-s","tb_ne2000_probe","-o",str(exe),
                           str(ROOT/"Hardware/atlas_ne2000_probe.sv"),
                           str(ROOT/"Hardware/tb_ne2000_probe.sv")],check=True)
        subprocess.run(run+[str(exe),f"+vectors={vec}",f"+count={count}"],check=True)


if __name__=="__main__":main()

#!/usr/bin/env python3
"""Independent SHA-256 padded-message vectors with an actual RTL compressor."""
import argparse, hashlib, random, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--verilator",type=Path,required=True)
    opt=parser.parse_args();rng=random.Random(4616)
    messages=[b"",b"abc",b"hello world",bytes(range(256))]
    messages += [rng.randbytes(n) for n in (1,55,56,63,64,65,125,128,129,1000,4096)]
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);fixture=path/"sha.txt"
        with fixture.open("w") as f:
            for msg in messages:
                data=msg+b"\x80"+bytes((55-len(msg))%64)+(len(msg)*8).to_bytes(8,"big")
                for i in range(0,len(data),64):
                    f.write(f"{int(i==0)} {int(i+64==len(data))} {data[i:i+64].hex()} {hashlib.sha256(msg).hexdigest()}\n")
        hw=ROOT/"Hardware"
        subprocess.run([str(opt.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module","tb_atlas_sha256_block","--Mdir",str(path/"obj"),"-j","2","-y",str(hw),str(hw/"tb_atlas_sha256_block.sv")],check=True,timeout=180)
        subprocess.run([str(path/"obj/Vtb_atlas_sha256_block"),f"+fixture={fixture}"],check=True,timeout=30)
if __name__=="__main__":main()

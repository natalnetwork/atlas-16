#!/usr/bin/env python3
"""Compare bounded 16-bit SHA stream with independent hashlib; real Verilator RTL."""
import argparse
import hashlib
import pathlib
import random
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verilator", required=True, type=pathlib.Path)
    parser.add_argument("--source", type=pathlib.Path, default=ROOT/"Hardware/atlas_sha256_stream.sv")
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    rng = random.Random(1601)
    sizes = [0,1,2,3,54,55,56,57,62,63,64,65,66,119,120,121,127,128,129,130,511,512,513,4096]
    vectors = [(n,rng.randrange(256),0) for n in sizes]
    vectors = [(n,83 if n==4096 else seed,stall) for n,seed,stall in vectors]
    vectors += [(rng.randrange(1800),rng.randrange(256),rng.randrange(1,4)) for _ in range(80)]
    if not args.quick:
        vectors += [(65536,0x53,0),(4194304,83,0)]
    with tempfile.TemporaryDirectory() as temp:
        path = pathlib.Path(temp)
        with (path/"vectors").open("w") as f:
            for n,seed,stall in vectors:
                msg=bytes(((i*73)^(i>>3)^(i>>11)^(i>>19)^seed)&255 for i in range(n))
                f.write(f"{n} {seed} {stall} {hashlib.sha256(msg).hexdigest()}\n")
        hw=ROOT/"Hardware"
        subprocess.run([str(args.verilator.resolve()),"--binary","--timing","--top-module","tb_atlas_sha256_stream","--Mdir",str(path/"obj"),"-j","4",str(hw/"tb_atlas_sha256_stream.sv"),str(args.source.resolve()),str(hw/"atlas_sha256_block.sv")],check=True,timeout=180)
        subprocess.run([str(path/"obj/Vtb_atlas_sha256_stream"),f"+fixture={path/'vectors'}"],check=True,timeout=120)
if __name__=="__main__":
    main()

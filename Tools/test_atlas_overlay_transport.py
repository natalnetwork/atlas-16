#!/usr/bin/env python3
"""Typed overlay protocol on real RTL memory, independent SHA-256 pin oracle."""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--verilator",type=Path,required=True);opt=a.parse_args()
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);fix=p/"digests.hex"
        digests=[]
        for count in range(1,5):
            n=24576+8192*count
            data=struct.pack(f"<{n}H",*((i*73^(count*0x1245)^(i>>3))&65535 for i in range(n)))
            digests.append(hashlib.sha256(data).hexdigest())
        fix.write_text("\n".join(digests)+"\n")
        hw=ROOT/"Hardware"
        subprocess.run([str(opt.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module","tb_atlas_overlay_transport","--Mdir",str(p/"obj"),"-j","2","-y",str(hw),str(hw/"tb_atlas_overlay_transport.sv")],check=True,timeout=240)
        subprocess.run([str(p/"obj/Vtb_atlas_overlay_transport"),f"+fixture={fix}"],check=True,timeout=90)
if __name__=="__main__":main()

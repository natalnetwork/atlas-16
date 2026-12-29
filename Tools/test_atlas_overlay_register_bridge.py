#!/usr/bin/env python3
"""Actual relative 32-bit register bridge, ATO1 and instruction memory."""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--verilator",type=Path,required=True);opt=a.parse_args()
    raw=struct.pack("<32768H",*((i*73^0x4a11^(i>>3))&65535 for i in range(32768)))
    pin=hashlib.sha256(raw).hexdigest();hw=ROOT/"Hardware"
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"obj"
        subprocess.run([str(opt.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module","tb_atlas_overlay_register_bridge","--Mdir",str(p),"-j","2","-y",str(hw),str(hw/"tb_atlas_overlay_register_bridge.sv")],check=True,timeout=240)
        subprocess.run([str(p/"Vtb_atlas_overlay_register_bridge"),f"+PIN={pin}"],check=True,timeout=120)
if __name__=="__main__":main()

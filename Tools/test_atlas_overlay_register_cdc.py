#!/usr/bin/env python3
"""Actual asynchronous ATB1 -> ATO1 -> instruction store tests.

Uses two unrelated clock ratios, full pinned images, no external access.
"""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--verilator",type=Path,required=True)
    opt=a.parse_args()
    raw=struct.pack("<32768H",*((i*73^0x4a11^(i>>3))&65535 for i in range(32768)))
    pin=hashlib.sha256(raw).hexdigest();hw=ROOT/"Hardware"
    sources=["tb_atlas_overlay_register_cdc","atlas_overlay_register_cdc",
             "atlas_overlay_register_bridge","atlas_overlay_transport",
             "atlas_sha256_block","atlas_instruction_overlay","atlas_ne2000_cdc_mailbox"]
    v=str(opt.verilator.resolve())
    subprocess.run([v,"--lint-only","--top-module","atlas_overlay_register_cdc",
                    str(hw/"atlas_overlay_register_cdc.sv"),
                    str(hw/"atlas_ne2000_cdc_mailbox.sv")],check=True)
    for h,d in ((7,11),(13,5)):
        with tempfile.TemporaryDirectory() as work:
            p=Path(work)/"obj"
            subprocess.run([v,"--binary","--timing","-Wno-fatal",
                "--top-module","tb_atlas_overlay_register_cdc",
                f"-GH_HALF={h}",f"-GD_HALF={d}","--Mdir",str(p),"-j","2",
                *(str(hw/(s+".sv")) for s in sources)],check=True,timeout=240)
            subprocess.run([str(p/"Vtb_atlas_overlay_register_cdc"),f"+PIN={pin}"],check=True,timeout=240)
    print("PASS both exact asynchronous clock ratios, coordinated reset, complete pinned loader")
if __name__=="__main__":main()

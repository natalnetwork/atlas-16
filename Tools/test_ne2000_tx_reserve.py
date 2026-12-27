#!/usr/bin/env python3
"""Exercise offline guest TXP reservation and exclusive NIC SRAM reads."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_probe.sv")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        out=str(Path(d)/"tx")
        subprocess.run(cc+["-g2012","-s","tb_ne2000_tx_reserve","-o",out,str(args.source),
          *[str(ROOT/"Hardware"/x) for x in ("atlas_ne2000_tx_plan.sv","tb_ne2000_tx_reserve.sv")]],check=True)
        subprocess.run(vv+[out],check=True)
if __name__=="__main__":main()

#!/usr/bin/env python3
"""Actual single SRAM RX/TX frontend; fixed independent FCS oracle."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
import zlib

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_rx_frontend.sv")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        before=bytes.fromhex("024154160001")+bytes((k*17+23)&255 for k in range(54))
        packet=bytes((1,0x47,64,0))+before+zlib.crc32(before).to_bytes(4,"little")
        Path(d,"packet.hex").write_text(packet.hex("\n")+"\n")
        subprocess.run(cc+["-g2012","-s","tb_ne2000_full_frontend","-o",str(Path(d,"nic")),str(args.source),
          *[str(ROOT/"Hardware"/(x+".sv")) for x in ("atlas_ne2000_probe","atlas_ne2000_rx_stage",
          "atlas_ne2000_rx_plan","atlas_ne2000_rx_writer","atlas_ne2000_tx_frontend","atlas_ne2000_tx_plan",
          "atlas_ne2000_tx_snapshot","tb_ne2000_full_frontend")]],check=True)
        subprocess.run(vv+[str(Path(d,"nic"))],cwd=d,check=True)
if __name__=="__main__":main()

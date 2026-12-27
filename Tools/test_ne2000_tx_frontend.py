#!/usr/bin/env python3
"""Exercise actual guest TXP to immutable offline snapshot."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_tx_frontend.sv")
    parser.add_argument("--probe",type=Path,default=ROOT/"Hardware/atlas_ne2000_probe.sv")
    parser.add_argument("--fault",action="store_true",help="inject response fault at actual stage boundary")
    args=parser.parse_args()
    if args.iverilog_root:
        tool=args.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        out=str(Path(d)/"tx")
        source=args.source
        if args.fault:
            # Inject a fault only at the stage response port; the actual
            # NIC SRAM response still drains and production source is unchanged.
            original=source.read_text()
            old=".frame_rsp_error(tx_rsp_error)"
            if original.count(old)!=1:
                raise ValueError("unexpected snapshot connection")
            source=Path(d)/"fault_frontend.sv"
            source.write_text(original.replace(old,".frame_rsp_error(tx_rsp_error||tx_rsp_valid)"))
        subprocess.run(cc+["-g2012","-s","tb_ne2000_tx_frontend","-o",out,str(source),str(args.probe),
          *[str(ROOT/"Hardware"/x) for x in ("atlas_ne2000_tx_plan.sv","atlas_ne2000_tx_snapshot.sv","tb_ne2000_tx_frontend.sv")]],check=True)
        subprocess.run(vv+[out]+(["+fault"] if args.fault else []),check=True)
if __name__=="__main__":main()

#!/usr/bin/env python3
"""Run isolated XSD controller RTL benches; no physical SDRAM required."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root", type=Path)
    args = parser.parse_args()
    default = root.parent / "toolchain/iverilog/usr"
    tool = args.iverilog_root or (default if default.exists() else None)
    if tool:
        tool = tool.resolve()
        lib = tool / "lib/x86_64-linux-gnu/ivl"
        compiler = [tool / "bin/iverilog", "-B", lib]
        simulator = [tool / "bin/vvp", "-M", lib]
    else:
        compiler, simulator = [shutil.which("iverilog")], [shutil.which("vvp")]
        if not all(compiler + simulator):
            parser.error("Icarus Verilog required; install it or specify --iverilog-root.")
    benches = {"tb_xsd_maintenance": ["atlas_xsd_maintenance.sv"],
               "tb_xsd_transfer": ["atlas_xsd_transfer.sv"],
               "tb_xsd_backend": ["atlas_xsd_backend.sv", "atlas_xsd_maintenance.sv",
                                  "atlas_xsd_transfer.sv", "sim/xsd_command_model.sv"]}
    with tempfile.TemporaryDirectory() as tmp:
        for tb, sources in benches.items():
            binfile = Path(tmp) / (tb + ".vvp")
            files = [root / "Hardware" / s for s in sources+[tb+".sv"]]
            subprocess.run([str(v) for v in compiler + ["-g2005-sv", "-s", tb, "-o", binfile] + files], check=True)
            subprocess.run([str(v) for v in simulator + [binfile]], check=True)
if __name__ == "__main__":
    main()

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
    parser.add_argument("--graphics", action="store_true", help="also run four complete VGA frames with competing busmasters")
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
                                  "atlas_xsd_transfer.sv", "sim/xsd_command_model.sv"],
               "tb_xsd_phy": ["atlas_xsd_phy.sv", "atlas_xsd_backend.sv", "atlas_xsd_maintenance.sv",
                              "atlas_xsd_transfer.sv", "sim/xsd_command_model.sv"]}
    if args.graphics:
        benches["tb_vga_xsd_pipeline"] = [
            "vga_controller.sv", "atlas_vga_pipeline.sv", "atlas_vga_frame_mailbox.sv",
            "atlas_vga_prefetch.sv", "atlas_vga_burst_prefetch.sv", "atlas_vga_progress.sv",
            "atlas_vga_line_pool.sv", "atlas_vga_line_slot.sv", "atlas_mem_burst_arbiter.sv",
            "atlas_xsd_backend.sv", "atlas_xsd_maintenance.sv", "atlas_xsd_transfer.sv",
            "sim/xsd_command_model.sv"]
    with tempfile.TemporaryDirectory() as tmp:
        for tb, sources in benches.items():
            binfile = Path(tmp) / (tb + ".vvp")
            files = [root / "Hardware" / s for s in sources+[tb+".sv"]]
            flags = ["-DATLAS_BEHAVIORAL_XSD_PHY"] if tb == "tb_xsd_phy" else []
            subprocess.run([str(v) for v in compiler + flags + ["-g2005-sv", "-s", tb, "-o", binfile] + files], check=True)
            subprocess.run([str(v) for v in simulator + [binfile]], check=True)
if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Standalone video diagnostic RTL tests, with no FPGA access."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
project = root / "Hardware/video_selftest"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iverilog-root", type=Path)
    args = p.parse_args()
    default = root.parent / "toolchain/iverilog/usr"
    tool = args.iverilog_root or (default if default.exists() else None)
    if tool:
        tool = tool.resolve()
        lib = tool / "lib/x86_64-linux-gnu/ivl"
        compiler = [tool / "bin/iverilog", "-B", lib]
        simulator = [tool / "bin/vvp", "-M", lib]
    else:
        compiler = [shutil.which("iverilog")]
        simulator = [shutil.which("vvp")]
        if not all(compiler + simulator):
            p.error("Install Icarus Verilog or specify --iverilog-root.")
    qsf = (project / "video_diag.qsf").read_text()
    sources = [(project / s).resolve() for s in re.findall(
        r"^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$", qsf, re.M)]
    assert len(sources) == 13 and all(s.is_file() for s in sources)
    sdc = (project / "video_diag.sdc").read_text()
    assert "-edges {2 4 6}" in sdc and "set_false_path" not in sdc
    assert ".PHASE_SHIFT_10NS(1)" in (project / "atlas_video_diag_top.sv").read_text()
    assert 'RESERVE_ALL_UNUSED_PINS_WEAK_PULLUP "AS INPUT TRI-STATED"' in qsf
    # Quartus 25.1 reads QSF -to braces as literal node-name characters.
    assert not re.search(r"-to\s+\{", qsf), "literal braces in Quartus node names"
    # '?' immediately after a sized number is lexed as an x/z digit by Quartus.
    for source in sources:
        assert not re.search(r"[0-9]+'[bBdDhHoO][0-9a-fA-FxXzZ_]+\?", source.read_text()), source
    with tempfile.TemporaryDirectory() as tmp:
        for top in ["tb_video_diag_core", "tb_diag_hdmi_init", "tb_video_diag_top_phase", "atlas_video_diag_top"]:
            binfile = Path(tmp) / (top + ".vvp")
            tb = [root / "Hardware" / (top + ".sv")] if top.startswith("tb_") else []
            subprocess.run([str(v) for v in compiler + ["-g2005-sv", "-s", top, "-o", binfile] + sources + tb], check=True)
            if tb:
                subprocess.run([str(v) for v in simulator + [binfile]], check=True)
                if top == "tb_diag_hdmi_init":
                    subprocess.run([str(v) for v in compiler + ["-g2005-sv", "-s", top,
                        "-Ptb_diag_hdmi_init.AUDIO_PROFILE=1", "-o", binfile] + sources + tb], check=True)
                    subprocess.run([str(v) for v in simulator + [binfile]], check=True)
                    subprocess.run([str(v) for v in compiler + ["-g2005-sv", "-s", top,
                        "-Ptb_diag_hdmi_init.WIDE_720=1", "-o", binfile] + sources + tb], check=True)
                    subprocess.run([str(v) for v in simulator + [binfile]], check=True)
            else:
                print("PASS board top elaboration only (no Quartus or physical board).", flush=True)

if __name__ == "__main__":
    main()

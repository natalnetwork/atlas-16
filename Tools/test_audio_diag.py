#!/usr/bin/env python3
"""Run digital audio diagnostic with actual CDC, I2S and I2C RTL, ideal PLL input."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iverilog-root",type=Path)
    args=p.parse_args()
    bundled=ROOT.parent/"toolchain/iverilog/usr"
    tool=args.iverilog_root or (bundled if bundled.exists() else None)
    if tool:
        tool=tool.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        compiler=[str(tool/"bin/iverilog"),"-B",str(lib)]
        simulator=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        compiler=[shutil.which("iverilog")];simulator=[shutil.which("vvp")]
        if not all(compiler+simulator):p.error("Icarus Verilog is required")
    sources=[ROOT/"Hardware"/s for s in (
        "tb_audio_diag_core.sv", "audio_selftest/atlas_audio_diag_core.sv",
        "atlas_hdmi_audio_link.sv", "atlas_hdmi_audio_bridge.sv", "atlas_audio_mailbox.sv",
        "atlas_i2s_tx.sv", "video_selftest/atlas_diag_hdmi_init.sv")]
    with tempfile.TemporaryDirectory() as d:
        image=Path(d)/"audio.vvp"
        subprocess.run(compiler+["-g2005-sv","-s","tb_audio_diag_core","-o",str(image)]+[str(s) for s in sources],check=True)
        subprocess.run(simulator+[str(image)],check=True)
    print("Digital diagnostic only; no generated PLL, Quartus fit or actual HDMI sink.")

if __name__=="__main__":main()

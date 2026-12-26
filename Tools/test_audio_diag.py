#!/usr/bin/env python3
"""Run digital audio diagnostic with actual CDC, I2S and I2C RTL, ideal PLL input."""
import argparse
from pathlib import Path
import shutil
import re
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
        # Test the actual physical-facing top against an abstract PLL source
        # that is NEVER listed in its Quartus source assignments.
        board=ROOT/"Hardware/audio_selftest"
        qsf=(board/"av_diag.qsf").read_text()
        base=(ROOT/"Hardware/video_selftest/video_diag.qsf").read_text()
        pin_pattern=r"^set_location_assignment (PIN_\S+) -to (\S+)$"
        pins=dict((name,pin) for pin,name in re.findall(pin_pattern,qsf,re.M))
        expected=dict((name,pin) for pin,name in re.findall(pin_pattern,base,re.M))
        expected.update({"SW[3]":"PIN_W20","HDMI_I2S0":"PIN_T13","HDMI_MCLK":"PIN_U11",
            "HDMI_LRCLK":"PIN_T11","HDMI_SCLK":"PIN_T12"})
        assert pins==expected and len(set(pins.values()))==46
        assert 'RESERVE_ALL_UNUSED_PINS_WEAK_PULLUP "AS INPUT TRI-STATED"' in qsf
        assert 'QIP_FILE atlas_audio_pll.qip' in qsf and not re.search(r'^set_global_assignment.*fixture',qsf,re.M)
        src=[(board/s).resolve() for s in re.findall(r"^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$",qsf,re.M)]
        assert all(x.is_file() for x in src)
        top_image=Path(d)/"av.vvp"
        fixture=ROOT/"Hardware/sim/atlas_audio_pll_fixture.sv"
        bench=ROOT/"Hardware/tb_av_diag_top.sv"
        subprocess.run(compiler+["-g2005-sv","-s","tb_av_diag_top","-o",str(top_image),str(fixture),str(bench)]+[str(s) for s in src],check=True)
        subprocess.run(simulator+[str(top_image)],check=True)
    print("Digital diagnostic only; no generated PLL, Quartus fit or actual HDMI sink.")

if __name__=="__main__":main()

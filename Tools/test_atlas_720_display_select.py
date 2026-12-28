#!/usr/bin/env python3
"""Exercise the frame-boundary 720p display selector with real RTL."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
exp=root/'Hardware/experimental'
tool=root.parent/'toolchain/iverilog/usr'
lib=tool/'lib/x86_64-linux-gnu/ivl'
with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'display.vvp'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_720_display_select','-o',str(exe),str(exp/'atlas_720_display_select.sv'),str(exp/'tb_atlas_720_display_select.sv')],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],check=True,timeout=20)
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_720_display_mmio','-o',str(exe),str(exp/'atlas_720_display_select.sv'),str(exp/'atlas_720_display_mmio.sv'),str(exp/'tb_atlas_720_display_mmio.sv')],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],check=True,timeout=20)

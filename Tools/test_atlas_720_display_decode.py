#!/usr/bin/env python3
"""Exhaustive Hack+/Classic decode, reset and retired write gating."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).resolve().parents[1]
hw=root/'Hardware'
tool=root.parent/'toolchain/iverilog/usr'
lib=tool/'lib/x86_64-linux-gnu/ivl'
sources=sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))
with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'decoder.vvp'
    for mode in (0,1):
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s','tb_atlas_mode',f'-Ptb_atlas_mode.DISPLAY_PROFILE={mode}',f'-Ptb_atlas_mode.TEXT_PROFILE={mode}','-o',str(exe),*map(str,sources),str(hw/'tb_atlas_mode.sv')],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],check=True,timeout=100)

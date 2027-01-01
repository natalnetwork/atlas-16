#!/usr/bin/env python3
"""Independent wire, policy and actual dual-sequencer I2C tests."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1];p=root/'Hardware/rom720_selftest';hw=root/'Hardware'
tool=root.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
with tempfile.TemporaryDirectory() as td:
 for name in ('reg_access','cold_policy','cold_hdmi'):
    top='tb_atlas_adv7513_'+name;exe=Path(td)/'test.vvp'
    sources=[p/('atlas_adv7513_'+x+'.sv') for x in ('reg_access','cold_policy','cold_hdmi')]+[hw/'video_selftest/atlas_diag_hdmi_init.sv',p/(top+'.sv')]
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,'-o',str(exe),*map(str,sources)],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],check=True,timeout=60)

#!/usr/bin/env python3
"""Exercise actual UART, MIDI, RTC boundary and periodic timer at 45 MHz."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1];hw=root/'Hardware';tool=root.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl';top='tb_atlas_45mhz_consumers'
with tempfile.TemporaryDirectory() as td:
 exe=Path(td)/'consumers.vvp';sources=sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))
 subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s',top,'-o',str(exe),*map(str,sources),str(hw/(top+'.sv'))],check=True)
 subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],check=True,timeout=60)

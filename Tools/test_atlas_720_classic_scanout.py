#!/usr/bin/env python3
"""Full 720p native Classic screen, independent synchronous-memory oracle."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]; exp=root/'Hardware/experimental'
tool=root.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
with tempfile.TemporaryDirectory() as td:
    out=Path(td)/'classic.vvp'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_720_classic_scanout','-o',str(out),
                    str(exp/'atlas_720_classic_scanout.sv'),str(exp/'tb_atlas_720_classic_scanout.sv')],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],check=True,timeout=120)

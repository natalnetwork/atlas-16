"""Standalone native text-grid arithmetic and 720p raster test."""
from pathlib import Path
import tempfile,subprocess
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware/experimental'
tool=ROOT.parent/'toolchain/iverilog/usr'
lib=tool/'lib/x86_64-linux-gnu/ivl'
with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'tb.vvp'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_720_cell_coords',
        '-o',str(exe),str(HW/'atlas_720_cell_coords.sv'),str(HW/'tb_atlas_720_cell_coords.sv')],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],check=True,timeout=60)

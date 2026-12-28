"""Actual RTL native 12x21 text image via real synchronous CPU and board top."""
from pathlib import Path
import tempfile,subprocess,argparse,hashlib
from PIL import Image
from build_text720_diag import build
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
P=HW/'text720_native_selftest'
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path);args=p.parse_args()
tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
src=[HW/'hack_cpu.sv',HW/'hack_rom.sv',HW/'hack_ram.sv',HW/'experimental/atlas_720_cell_coords.sv',
     HW/'experimental/atlas_720_text_mode.sv',HW/'experimental/atlas_854_text_mmio.sv',
     HW/'video_selftest/atlas_diag_hdmi_init.sv',P/'atlas_text720_diag_core.sv',
     HW/'text720_selftest/atlas_text720_diag_top.sv',HW/'sim/atlas_text_pixel_pll_fixture.sv',
     P/'tb_atlas_text720_native_top.sv']
with tempfile.TemporaryDirectory() as td:
    d=Path(td);build(d,native=True)
    exe=d/'tb.vvp'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_text720_native_top','-o',str(exe),*map(str,src)],cwd=d,check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=600)
    im=Image.open(d/'720p-native-board-frame.ppm');assert im.size==(1280,720);im.load()
    if args.capture:
        im.save(args.capture)
        print('Native image PNG SHA256',hashlib.sha256(args.capture.read_bytes()).hexdigest())

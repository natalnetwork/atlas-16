#!/usr/bin/env python3
"""Actual native guarded core desktop ROM, complete DDR and pixel oracle."""
from pathlib import Path
import argparse,subprocess,hashlib
from PIL import Image
from atlas_desktop_demo import build
ROOT=Path(__file__).resolve().parents[1]
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('output',type=Path)
    cli.add_argument('--font',type=Path,default=ROOT/'Software/fonts/liberation-mono-2.1.5-bold.ttf');cli.add_argument('--streamline',action='store_true');a=cli.parse_args()
    d=a.output.resolve();meta=build(a.font,d,streamline=a.streamline)
    hw=ROOT/'Hardware';exp=hw/'experimental';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    sources=[*sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')),*sorted(exp.glob('atlas_*.sv'))]
    top='tb_atlas_native_desktop';exe=d/'desktop.vvp'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s',top,
                    f'-P{top}.ROM_WORDS={meta["rom_words"]}',f'-P{top}.FONT_FILE="{exp/"atlas_native12x21.hex"}"',
                    '-o',str(exe),*map(str,sources),str(exp/(top+'.sv'))],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=2400)
    actual=Image.open(d/'actual-frame.ppm');ref=Image.open(d/'Atlas16-Desktop-Reference-720p.png')
    assert actual.size==ref.size==(1280,720) and actual.tobytes()==ref.tobytes()
    path=d/'Atlas16-Desktop-RTL-720p.png';actual.save(path)
    print('PASS actual captured native desktop pixel-identical PNG',hashlib.sha256(path.read_bytes()).hexdigest())
if __name__=='__main__':main()

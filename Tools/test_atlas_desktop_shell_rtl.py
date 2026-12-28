#!/usr/bin/env python3
"""Actual shell desktop command, protected DDR, timer and Escape key."""
from pathlib import Path
import argparse,subprocess
from atlas_desktop_demo import scene,render
from atlas_graphics_font import import_font
from build_atlas_os_boot import build_boot
ROOT=Path(__file__).resolve().parents[1]
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('output',type=Path)
    cli.add_argument('--font',type=Path,default=ROOT/'Software/fonts/liberation-mono-2.1.5-bold.ttf');cli.add_argument("--pointer",action="store_true");a=cli.parse_args()
    d=a.output.resolve();d.mkdir(parents=True,exist_ok=False)
    meta=build_boot(d,desktop_font=a.font,desktop_pointer=a.pointer);(d/'desktop.hex').write_bytes((d/'atlas_boot.hex').read_bytes())
    expected=render(scene(import_font(a.font,size=14),escape=True))
    (d/'expected.hex').write_text(''.join(f'{expected[i]<<8|expected[i+1]:04x}\n' for i in range(0,len(expected),2)))
    hw=ROOT/'Hardware';exp=hw/'experimental';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    sources=[*sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')),*sorted(exp.glob('atlas_*.sv'))]
    top='tb_atlas_native_desktop_shell';exe=d/'shell.vvp'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s',top,
                    f'-P{top}.POINTER_MODE={int(a.pointer)}',f'-P{top}.ROM_WORDS={meta["rom_words"]}',f'-P{top}.FONT_FILE="{exp/"atlas_native12x21.hex"}"',
                    '-o',str(exe),*map(str,sources),str(exp/(top+'.sv'))],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=3600)
if __name__=='__main__':main()

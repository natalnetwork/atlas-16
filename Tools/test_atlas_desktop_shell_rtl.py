#!/usr/bin/env python3
"""Actual shell desktop command, protected DDR, timer and Escape key."""
from pathlib import Path
import argparse,subprocess
from atlas_desktop_demo import scene,render
from atlas_graphics_font import import_font
from atlas_desktop_cursor_asm import cursor_words
from build_atlas_os_boot import build_boot
from hackasm import first_pass
ROOT=Path(__file__).resolve().parents[1]
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('output',type=Path)
    cli.add_argument('--font',type=Path,default=ROOT/'Software/fonts/liberation-mono-2.1.5-bold.ttf');cli.add_argument("--pointer",action="store_true");cli.add_argument("--cursor",action="store_true");cli.add_argument("--compact",action="store_true");cli.add_argument("--cursor-compact",action="store_true");cli.add_argument("--scene-compact",action="store_true");cli.add_argument("--shell-compact",action="store_true");cli.add_argument("--combined",action="store_true",help="exact compact pointer+cursor+BEEP+PUTHEX ROM");a=cli.parse_args();
    if a.combined:a.cursor=True;a.compact=True
    if a.cursor:a.pointer=True
    d=a.output.resolve();d.mkdir(parents=True,exist_ok=False)
    meta=build_boot(d,desktop_font=a.font,desktop_pointer=a.pointer,desktop_cursor=a.cursor,desktop_compact=a.compact,cursor_compact=a.cursor_compact,scene_compact=a.scene_compact,shell_compact=a.shell_compact,sound_test=a.combined,monitor_import=a.combined);(d/'desktop.hex').write_bytes((d/'atlas_boot.hex').read_bytes())
    print(f"ROM words={meta['rom_words']} combined={a.combined}",flush=True)
    if a.cursor:(d/"cursor-tile.hex").write_text("".join(f"{w:04x}\n" for w in cursor_words()))
    expected=render(scene(import_font(a.font,size=14),escape=True))
    (d/'expected.hex').write_text(''.join(f'{expected[i]<<8|expected[i+1]:04x}\n' for i in range(0,len(expected),2)))
    key_pc=first_pass((d/"atlas_boot.asm").read_text().splitlines())["KEY_POLL"]
    hw=ROOT/'Hardware';exp=hw/'experimental';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    sources=[*sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')),*sorted(exp.glob('atlas_*.sv'))]
    top='tb_atlas_native_desktop_shell';exe=d/'shell.vvp'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s',top,
                    f'-P{top}.COMBINED_MODE={int(a.combined)}',f'-P{top}.POINTER_MODE={int(a.pointer)}',f'-P{top}.CURSOR_MODE={int(a.cursor)}',f'-P{top}.KEY_POLL_PC={key_pc}',f'-P{top}.ROM_WORDS={meta["rom_words"]}',f'-P{top}.FONT_FILE="{exp/"atlas_native12x21.hex"}"',
                    '-o',str(exe),*map(str,sources),str(exp/(top+'.sv'))],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=3600)
if __name__=='__main__':main()

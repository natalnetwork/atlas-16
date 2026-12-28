#!/usr/bin/env python3
"""Actual Hack+ guest cursor upload/move/hide through protected DDR and native scanout."""
from pathlib import Path
import subprocess,sys,argparse
from atlas_desktop_cursor_asm import cursor_asm,cursor_words
ROOT=Path(__file__).resolve().parents[1]
def main():
    cli=argparse.ArgumentParser();cli.add_argument('output',type=Path);cli.add_argument('--compact',action='store_true');a=cli.parse_args()
    d=a.output.resolve();d.mkdir(parents=True,exist_ok=False)
    src=d/'cursor.asm';out=d/'cursor.hack'
    src.write_text('''
@VGA_MODE
M=1
@VGA_COMMIT
M=1
(VGA_WAIT)
@VGA_STATUS
D=M
@VGA_WAIT
D;JNE
@CURSOR_INITIALIZED
D=A
@14087
M=D
@GFX_CURSOR_INIT
0;JMP
(CURSOR_INITIALIZED)
@60
D=A
@14076
M=D
@40
D=A
@14077
M=D
@14078
M=1
@CURSOR_SHOWN
D=A
@14087
M=D
@GFX_CURSOR_UPDATE
0;JMP
(CURSOR_SHOWN)
@24708
M=1
(WAIT_MOVE)
@KBD
D=M
@65
D=D-A
@WAIT_MOVE
D;JNE
@80
D=A
@14076
M=D
@55
D=A
@14077
M=D
@CURSOR_MOVED
D=A
@14087
M=D
@GFX_CURSOR_UPDATE
0;JMP
(CURSOR_MOVED)
(WAIT_HIDE)
@KBD
D=M
@66
D=D-A
@WAIT_HIDE
D;JNE
@CURSOR_HIDDEN
D=A
@14087
M=D
@GFX_CURSOR_HIDE
0;JMP
(CURSOR_HIDDEN)
@CURSOR_HIDDEN
0;JMP
'''+cursor_asm(compact=a.compact))
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(src),'-o',str(out)],check=True)
    rom=[int(w,2) for w in out.read_text().splitlines()]
    (d/'cursor.hex').write_text(''.join(f'{w:04x}\n' for w in rom))
    (d/'cursor-tile.hex').write_text(''.join(f'{w:04x}\n' for w in cursor_words()))
    hw=ROOT/'Hardware';exp=hw/'experimental';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    sources=[*sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')),*sorted(exp.glob('atlas_*.sv'))]
    top='tb_atlas_native_cursor';exe=d/'cursor.vvp'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s',top,
      f'-P{top}.ROM_WORDS={len(rom)}',f'-P{top}.FONT_FILE="{exp/"atlas_native12x21.hex"}"','-o',str(exe),*map(str,sources),str(exp/(top+'.sv'))],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=1800)
if __name__=='__main__':main()

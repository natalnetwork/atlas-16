#!/usr/bin/env python3
"""Actual HPS-loaded guest FILL/PRESENT through native display and guard."""
from pathlib import Path
import subprocess,tempfile,sys
ROOT=Path(__file__).resolve().parents[1]
def main():
    hw=ROOT/'Hardware';exp=hw/'experimental';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=d/'present.asm'
        wrapper='''@16395
D=A
@BANK_CTRL
M=D
(GFX_TEST_WAIT)
@13755
D=M
@GFX_TEST_WAIT
D;JEQ
D=D-1
@GFX_TEST_PRESENT
D;JNE
@GFX_TEST_DONE
D=A
@13720
M=D
@GFX_NATIVE_FILL
0;JMP
(GFX_TEST_PRESENT)
@GFX_TEST_DONE
D=A
@13745
M=D
@GFX_NATIVE_PRESENT
0;JMP
(GFX_TEST_DONE)
@13755
M=0
@13760
M=1
@GFX_TEST_WAIT
0;JMP
'''
        src.write_text(wrapper+'\n'.join((ROOT/'Software/os'/n).read_text() for n in ('graphics_native_clip.asm','graphics_native_fill.asm','graphics_native_present.asm')))
        out=d/'present.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(src),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        (d/'present.hex').write_text(''.join(f'{w:04x}\n' for w in rom))
        sources=[*sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')),*sorted(exp.glob('atlas_*.sv'))]
        top='tb_atlas_native_graphics_present';exe=d/'present.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s',top,
                        f'-P{top}.ROM_WORDS={len(rom)}',f'-P{top}.FONT_FILE="{exp/"atlas_native12x21.hex"}"',
                        '-o',str(exe),*map(str,sources),str(exp/(top+'.sv'))],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=1500)
if __name__=='__main__':main()

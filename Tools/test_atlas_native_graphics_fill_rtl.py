#!/usr/bin/env python3
"""Actual native core RMW/FILL guest + protected native-memory oracle."""
from pathlib import Path
import argparse,subprocess,tempfile,sys
ROOT=Path(__file__).resolve().parents[1]
def vector(case):
    x,y,w,h,c,target,active=case
    status=0;x0=max(x,0);y0=max(y,0);x1=min(x+w,854);y1=min(y+h,480)
    if w>32767 or h>32767 or c>255:status=1
    elif x1<=x0 or y1<=y0:x0=y0=x1=y1=0
    elif target not in (0,1) or active not in (0,1,2) or target==active:status=2
    words=0 if status or x1<=x0 or y1<=y0 else ((x1-1)//2-x0//2+1)*(y1-y0)
    return (*[v&65535 for v in (x,y,w,h,c,target,active,status)],x0&0xffffffff,y0&0xffffffff,x1&0xffffffff,y1&0xffffffff,words)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--full',action='store_true');a=p.parse_args()
    hw=ROOT/'Hardware';exp=hw/'experimental';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    cases=[(0,0,854,480,0x37,0,2)] if a.full else [
        (505,9,4,2,0x12,0,2),(511,9,4,2,0x65,1,0),(853,479,1,1,0x9a,1,0),
        (852,479,1,1,0xab,0,1),(-3,-2,11,8,0x98,1,2),(1,0,1,480,0xeb,0,1),
        (852,479,32767,32767,0x22,1,0),(0,0,65535,5,0,0,2),(0,0,0,5,0,1,0),
        (0,0,1,1,0x80,0,0),(0,0,1,1,0x80,2,0),(0,0,1,1,0x80,0,7)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);asm=d/'fill.asm'
        asm.write_text('@16395\nD=A\n@BANK_CTRL\nM=D\n@GFX_TEST_DONE\nD=A\n@13720\nM=D\n@GFX_NATIVE_FILL\n0;JMP\n(GFX_TEST_DONE)\n@13743\nM=1\n(GFX_TEST_STOP)\n@GFX_TEST_STOP\n0;JMP\n'+(ROOT/'Software/os/graphics_native_clip.asm').read_text()+'\n'+(ROOT/'Software/os/graphics_native_fill.asm').read_text())
        out=d/'fill.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        (d/'fill.hex').write_text(''.join(f'{w:04x}\n' for w in rom))
        (d/'cases.hex').write_text(''.join(' '.join(f'{v:08x}' for v in vector(case))+'\n' for case in cases))
        sources=[*sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')),*sorted(exp.glob('atlas_*.sv'))]
        top='tb_atlas_native_graphics_fill';exe=d/'fill.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s',top,
                        f'-P{top}.ROM_WORDS={len(rom)}',f'-P{top}.CASES={len(cases)}',f'-P{top}.FONT_FILE="{exp/"atlas_native12x21.hex"}"',
                        '-o',str(exe),*map(str,sources),str(exp/(top+'.sv'))],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=1500)
if __name__=='__main__':main()

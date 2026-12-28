#!/usr/bin/env python3
"""Real native core + guarded DDR oracle for clipped transparent glyphs."""
from pathlib import Path
import argparse,subprocess,tempfile,sys
from atlas_text_font import import_bdf
ROOT=Path(__file__).resolve().parents[1]
def vector(case,rows):
    x,y,w,h,c,target,front,q=case
    if not (1<=w<=16 and 1<=h<=16 and 0<=c<=255) or any(r>>w for r in rows[:h]):status=1
    elif x>=854 or x+w<=0 or y>=480 or y+h<=0 or not any(rows[:h]):status=0
    elif target not in (0,1) or front not in (0,1,2) or target==front or q:status=2
    else:status=0
    words=set()
    if not status and 1<=w<=16 and 1<=h<=16:
        for yy in range(h):
            for xx in range(w):
                if rows[yy]>>xx&1 and 0<=x+xx<854 and 0<=y+yy<480:words.add((y+yy)*427+(x+xx)//2)
    return (*[v&0xffffffff for v in case],status,len(words),*(rows+[0xbeef]*16)[:16])
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--font',type=Path,help='optional local licensed TTF/OTF, never bundled');a=cli.parse_args()
    hw=ROOT/'Hardware';exp=hw/'experimental';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    glyphs=import_bdf((ROOT/'Software/fonts/terminus-4.48-u14n.bdf').read_text())
    def mask(char):return [int(f'{r:08b}'[::-1],2) for r in glyphs[ord(char)]]
    cases=[
        ((505,9,16,3,0xe0,0,2,0),[0xffff,0x5555,0x8001]),
        ((511,9,16,3,0x12,1,0,0),[0xaaaa,0xffff,0x8000]),
        ((-3,-2,7,6,0x9a,1,2,0),[0x7f,0x11,0x55,0x7f,1,0x40]),
        ((850,477,7,6,0x34,0,2,0),[0x7f]*6),
        ((853,479,1,1,0xff,1,0,0),[1]),
        ((100,50,8,14,0xff,0,2,0),mask('W')),
        ((105,70,8,14,0xe0,1,0,0),mask('i')),
        ((120,90,8,14,0x1c,0,1,0),mask('g')),
        ((0,0,16,16,0xaa,1,0,0),[0]*16),
        ((0,0,3,4,0x12,0,2,0),[7,3,5,8]),
        ((0,0,1,1,256,0,2,0),[1]),
        ((0,0,3,3,0x12,0,0,0),[7,3,5]),
        ((0,0,3,3,0x12,0,2,1),[7,3,5]),
        ((32767,32767,16,16,0xff,0,2,0),[0xffff]*16),
    ]
    if a.font:
        from atlas_graphics_font import import_font
        pack=import_font(a.font,size=14)
        for i,char in enumerate('Wig'):
            g=pack.glyphs[ord(char)]
            cases.append(((200+i*20+g.left,100+g.top,g.width,g.height,0xff,i%2,2,0),list(g.rows)))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);asm=d/'glyph.asm'
        asm.write_text('@16395\nD=A\n@BANK_CTRL\nM=D\n@GFX_TEST_DONE\nD=A\n@14005\nM=D\n@GFX_NATIVE_GLYPH\n0;JMP\n(GFX_TEST_DONE)\n@14024\nM=1\n(GFX_TEST_STOP)\n@GFX_TEST_STOP\n0;JMP\n'+'\n'.join((ROOT/'Software/os'/n).read_text() for n in ('graphics_native_glyph.asm','graphics_native_clip.asm','graphics_native_fill.asm')))
        out=d/'glyph.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        (d/'glyph.hex').write_text(''.join(f'{w:04x}\n' for w in rom))
        (d/'cases.hex').write_text(''.join(' '.join(f'{v:08x}' for v in vector(case,rows))+'\n' for case,rows in cases))
        sources=[*sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')),*sorted(exp.glob('atlas_*.sv'))]
        top='tb_atlas_native_graphics_glyph';exe=d/'glyph.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s',top,
                        f'-P{top}.ROM_WORDS={len(rom)}',f'-P{top}.CASES={len(cases)}',f'-P{top}.FONT_FILE="{exp/"atlas_native12x21.hex"}"',
                        '-o',str(exe),*map(str,sources),str(exp/(top+'.sv'))],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=1500)
if __name__=='__main__':main()

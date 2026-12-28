#!/usr/bin/env python3
"""Assembled desktop draw routine and separate scene reference."""
from pathlib import Path
import argparse,tempfile,struct,subprocess,sys,hashlib
from PIL import Image,ImageDraw
from atlas_graphics_font import import_font
from atlas_desktop_demo import scene,render,raster720,draw_asm,Rect,GlyphDraw
from test_atlas_graphics_execute import ExecutionModel,A,SPAN
ROOT=Path(__file__).resolve().parents[1]
def main():
    cli=argparse.ArgumentParser();cli.add_argument('--font',type=Path,default=ROOT/'Software/fonts/liberation-mono-2.1.5-bold.ttf');cli.add_argument('--compact',action='store_true');a=cli.parse_args()
    pack=import_font(a.font,size=14)
    commands=scene(pack)
    assert isinstance(commands[0],Rect) and (commands[0].x,commands[0].y,commands[0].w,commands[0].h)==(0,0,854,480)
    assert sum(isinstance(c,GlyphDraw) for c in commands)>30
    logical=render(commands)
    assert len(logical)==854*480
    # Independent PIL painting of rectangles and exact binary masks.
    independent=Image.new('L',(854,480),0);draw=ImageDraw.Draw(independent)
    for c in commands:
        if isinstance(c,Rect):draw.rectangle((c.x,c.y,c.x+c.w-1,c.y+c.h-1),fill=c.color)
        else:
            for yy,row in enumerate(c.rows[:c.h]):
                for xx in range(c.w):
                    if row>>xx&1:draw.point((c.x+xx,c.y+yy),fill=c.color)
    assert logical==independent.tobytes()
    image=raster720(logical);assert image.size==(1280,720)
    for x,y in ((0,0),(1279,719),(640,360),(70,100),(300,400)):
        col=logical[(y*2//3)*854+x*427//640];r=col>>5;g=(col>>2)&7;b=col&3
        assert image.getpixel((x,y))==((r<<5)|(r<<2)|(r>>1),(g<<5)|(g<<2)|(g>>1),b*85)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=d/'draw.asm';out=d/'draw.hack'
        wrapper='@DONE\nD=A\n@14048\nM=D\n@GFX_DEMO_DRAW\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'
        src.write_text(wrapper+draw_asm(commands,compact=a.compact)+'\n'+'\n'.join((ROOT/'Software/os'/n).read_text() for n in ('graphics_native_glyph.asm','graphics_native_clip.asm','graphics_native_fill.asm')))
        subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(src),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        assert len(rom)<32768
        if a.compact:
            assert len(draw_asm(commands,compact=True).splitlines())<len(draw_asm(commands).splitlines())*0.85
        def execute(error_at=0):
            m=ExecutionModel(error_at=error_at);m.ram[13721]=0;m.ram[13722]=2;m.ram[13747]=0
            for steps in range(4_000_000):
                m.step(rom[m.pc])
                if m.pc==6:break
            else:raise AssertionError(('desktop guest timeout',m.pc))
            assert m.ram[13744]==0 and m.events==0 and m.ram[13722]==2
            return m,steps+1
        m,steps=execute()
        assert m.ram[14050]==0 and len(m.writes)==SPAN
        expected=[(logical[i]<<8)|logical[i+1] for i in range(0,len(logical),2)]
        assert [m.writes[A+i] for i in range(SPAN)]==expected
        fault,_=execute(error_at=2)
        assert fault.ram[14050]==4 and fault.events==0 and fault.ram[13744]==0 and fault.starts==2
        print(f'PASS actual assembled desktop draw: {len(commands)} operations, {len(rom)} ROM words, {SPAN} exact words, {steps} instructions, failed second draw discarded; preview SHA256 {hashlib.sha256(image.tobytes()).hexdigest()}')
if __name__=='__main__':main()

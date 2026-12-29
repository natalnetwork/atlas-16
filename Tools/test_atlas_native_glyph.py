#!/usr/bin/env python3
"""Actual assembled transparent glyph via native FILL, independent pixel oracle."""
from pathlib import Path
import argparse,random,subprocess,sys,tempfile
from test_atlas_native_graphics_fill import (
 GraphicsMachine,BANK,BLIT_START,BLIT_DST_LO,BLIT_DST_HI,BLIT_W,BLIT_H,BLIT_COLOR,BLIT_OP)
from hack_ref import Hack
ROOT=Path(__file__).resolve().parents[1]
class GlyphMachine(GraphicsMachine):
    def __init__(self,target,front,**flags):
        self.quarantine=flags.pop('quarantine',False);self.error_at=flags.pop('error_at',0);self.vertical_merge=flags.pop('vertical_merge',False)
        super().__init__(target,front,**flags)
    def write(self,a,v):
        v&=65535
        if a<0x4000:
            assert 13700<=a<=13743 or (14005<=a<=14023 or (self.vertical_merge and 14025<=a<=14026)),f'non-owned RAM write {a}'
            return Hack.write(self,a,v)
        if a==BLIT_START:
            self.io.append((a,v))
            assert self.native and self.target in (0,1) and self.target!=self.active and not self.quarantine
            assert v==1 and not self.busy and not self.force_busy
            base=self.regs[BLIT_DST_LO]|(self.regs[BLIT_DST_HI]<<16)
            w,h,c=self.regs[BLIT_W],self.regs[BLIT_H],self.regs[BLIT_COLOR]
            assert self.regs[BLIT_OP]==1 and 1<=w<=16 and 1<=h<=(16 if self.vertical_merge else 1) and 0<=c<=255
            self.starts.append((base,w,h,c));self.busy=5
            if self.timeout:return
            if self.error or (self.error_at and len(self.starts)==self.error_at):self.sticky=2;return
            self.sticky=0
            for y in range(h):
                for x in range(0,w,2):
                    word=base+y*427+x//2;self.check_word(word)
                    prior=self.writes.get(word,self.original(word))
                    self.writes[word]=(c<<8)|(c if x+1<w else prior&255)
            return
        assert not self.quarantine
        return super().write(a,v)
def expected(m,case,rows):
    x,y,w,h,c=case;out={}
    if not (1<=w<=16 and 1<=h<=16 and 0<=c<=255):return 1,out
    if any(r>>w for r in rows[:h]):return 1,out
    pixels=[(x+xx,y+yy) for yy in range(h) for xx in range(w)
            if rows[yy]>>xx&1 and 0<=x+xx<854 and 0<=y+yy<480]
    if x>=854 or x+w<=0 or y>=480 or y+h<=0:return 0,out
    if not any(rows[:h]):return 0,out
    if not m.native or m.target not in (0,1) or m.active not in (0,1,2) or m.target==m.active or m.quarantine:return 2,out
    if m.force_busy:return 3,out
    for xx,yy in pixels:
        word=m.base+yy*427+xx//2;prior=out.get(word,m.original(word))
        out[word]=(c<<8)|(prior&255) if xx%2==0 else (prior&0xff00)|c
    return 0,out

def main():
    cli=argparse.ArgumentParser();cli.add_argument("--vertical-merge",action="store_true");a=cli.parse_args()
    cases=[
        ((0,0,1,1,15),[1],0,2,{}),((1,0,1,1,0),[1],1,0,{}),
        ((505,9,16,3,0xe0),[0xffff,0x5555,0x8001],0,1,{}),
        ((-3,-2,7,6,0x9a),[0x7f,0x11,0x55,0x7f,0x01,0x40],1,2,{}),
        ((850,477,7,6,0x34),[0x7f]*6,0,2,{}),
        ((853,479,1,1,0xff),[1],1,0,{}),((853,479,5,3,0xff),[0x10,1,2],0,2,{}),
        ((-32768,-32768,16,16,0xff),[0xffff]*16,0,2,{}),
        ((32767,32767,16,16,0xff),[0xffff]*16,1,0,{}),
        ((0,0,16,16,0xaa),[0]*16,1,0,{}),
        ((0,0,0,1,0),[0],0,2,{}),((0,0,17,1,0),[0],0,2,{}),
        ((0,0,1,0,0),[0],0,2,{}),((0,0,1,17,0),[0]*16,0,2,{}),
        ((0,0,1,1,256),[1],0,2,{}),((0,0,1,1,0xffff),[1],0,2,{}),
        ((0,0,3,4,0x12),[7,3,5,8],0,2,{}), # invalid final row before first span
        ((0,0,3,3,0x12),[7,3,5],0,0,{}),((0,0,3,3,0x12),[7,3,5],2,0,{}),
        ((0,0,3,3,0x12),[7,3,5],0,3,{}),((0,0,3,3,0x12),[7,3,5],0,2,{'native':False}),
        ((0,0,3,3,0x12),[7,3,5],0,2,{'quarantine':True}),
        ((0,0,3,3,0x12),[7,3,5],0,2,{'busy':True}),
    ]
    rng=random.Random(0x14032)
    for _ in range(72):
        w,h=rng.randrange(1,17),rng.randrange(1,17)
        cases.append(((rng.randrange(-20,875),rng.randrange(-20,500),w,h,rng.randrange(256)),
                      [rng.randrange(1<<w) for i in range(h)],rng.randrange(2),2,{}))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=d/'glyph.asm';out=d/'glyph.hack'
        glyph=ROOT/'Software/os/graphics_native_glyph.asm'
        assert glyph.exists(),'native glyph primitive is not implemented'
        source=glyph.read_text()
        if a.vertical_merge:
            from atlas_glyph_run_merge import enable_vertical_merge
            source=enable_vertical_merge(source)
        src.write_text('@DONE\nD=A\n@14005\nM=D\n@GFX_NATIVE_GLYPH\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+source+'\n'+(ROOT/'Software/os/graphics_native_clip.asm').read_text()+'\n'+(ROOT/'Software/os/graphics_native_fill.asm').read_text())
        subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(src),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        def execute(case,rows,target,front,flags):
            m=GlyphMachine(target,front,vertical_merge=a.vertical_merge,**flags)
            rows=(rows+[0xbeef]*16)[:16];m.ram[14000:14005]=[x&65535 for x in case];m.ram[14032:14048]=rows
            m.ram[13721]=target;m.ram[13722]=front;m.ram[13747]=int(m.quarantine)
            for steps in range(7_000_000 if m.timeout else 500_000):
                m.step(rom[m.pc])
                if m.pc==6:break
            else:raise AssertionError(('glyph timeout',case,m.pc))
            assert m.ram[14000:14005]==[x&65535 for x in case] and m.ram[14032:14048]==rows
            assert m.ram[13721:13723]==[target,front] and m.bank==m.initial_bank
            return m,steps+1
        changed=total_steps=max_steps=0
        for case,rows,target,front,flags in cases:
            m,steps=execute(case,rows,target,front,flags)
            status,words=expected(m,case,rows)
            assert m.ram[14006]==status,(case,rows,flags,m.ram[14006],status)
            assert m.writes==words,(case,rows,flags,len(m.writes),len(words))
            if not words:assert not m.io,(case,status,m.io)
            changed+=len(words);total_steps+=steps;max_steps=max(max_steps,steps)
        for flags,status in [({'error_at':2},4),({'timeout':True},5)]:
            case=(2,1,8,2,0x55);rows=[0x33,0xff]
            m,steps=execute(case,rows,0,2,flags)
            assert m.ram[14006]==status and len(m.starts)==(2 if status==4 else 1)
            # Only the first completed span can have modified the back.
            assert len(m.writes)==(1 if status==4 else 0)
        # Long identical full masks must become one DMA rectangle.
        case=(10,20,8,16,0x55);rows=[255]*16
        m,steps=execute(case,rows,0,2,{})
        assert m.writes==expected(m,case,rows)[1]
        assert len(m.starts)==(1 if a.vertical_merge else 16),(m.starts,steps)
        print(f"PASS repeated row rectangle: {len(m.starts)} blits, {steps} instructions")
        print(f'PASS assembled native glyph {len(cases)+2} cases, {changed} exact changed words, {total_steps} retired instructions, max valid/preflight {max_steps}')
if __name__=='__main__':main()

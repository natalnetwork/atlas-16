#!/usr/bin/env python3
"""Actual trusted Hack FILL subroutine with independent bounded MMIO oracle.

The host model checks instruction-level effects and packed words, not
the DDR timing contract; actual full-core RTL tests are separate.
"""
from pathlib import Path
import random,subprocess,sys,tempfile
from hack_ref import Hack
from atlas_graphics import NATIVE_854
ROOT=Path(__file__).resolve().parents[1]
SPAN=204960
BANK=0x6430
BLIT_DST_LO,BLIT_DST_HI,BLIT_W,BLIT_H,BLIT_COLOR,BLIT_OP,BLIT_START,BLIT_BUSY=0x6202,0x6203,0x6204,0x6205,0x6206,0x6208,0x6209,0x620a
MODE_STATUS=0x6085
class GraphicsMachine(Hack):
    def __init__(self,target,active,native=True,busy=False,error=False,timeout=False):
        super().__init__()
        self.target=target;self.active=active;self.native=native
        self.initial_bank=0x400b;self.bank=self.initial_bank
        self.busy=4 if busy else 0;self.force_busy=busy;self.error=error
        self.timeout=timeout;self.sticky=0;self.regs={}
        self.writes={};self.reads={};self.starts=[];self.io=[]
        self.base=NATIVE_854.bases[target] if target in (0,1) else 0
    def original(self,word):
        return (((word*37+17)&255)<<8)|((word*61+93)&255)
    def check_word(self,word):
        assert self.native and self.target in (0,1) and self.target!=self.active
        assert self.base<=word<self.base+SPAN,f'outside owned back surface {word:06x}'
    def read(self,address):
        if address==MODE_STATUS:return 0x8000 if self.native else 0
        if address==BANK:return self.bank if self.native else 0
        if address==BLIT_BUSY:
            if self.force_busy or (self.starts and self.timeout):return 1
            if self.busy:self.busy-=1;return 1
            return self.sticky
        if 0x7000<=address<=0x7fff:
            word=((self.bank&0x3fff)<<12)+(address-0x7000)
            self.check_word(word);self.reads[word]=self.reads.get(word,0)+1
            return self.writes.get(word,self.original(word))
        return super().read(address)
    def write(self,address,value):
        value&=0xffff
        if address<0x4000:
            assert 13705<=address<=13714 or 13720<=address<=13743,f'non-owned RAM write {address}'
            return super().write(address,value)
        self.io.append((address,value))
        assert self.native and self.target in (0,1) and self.target!=self.active
        if address==BANK:self.bank=value&0x7fff;return
        if 0x7000<=address<=0x7fff:
            assert not self.bank&0x4000,'unexpected protected-bank write'
            word=((self.bank&0x3fff)<<12)+(address-0x7000)
            self.check_word(word);self.writes[word]=value;return
        if address in (BLIT_DST_LO,BLIT_DST_HI,BLIT_W,BLIT_H,BLIT_COLOR,BLIT_OP):
            assert not self.busy and not self.force_busy
            self.regs[address]=value;return
        if address==BLIT_START:
            assert value==1 and not self.busy and not self.force_busy and not self.starts
            base=self.regs[BLIT_DST_LO]|(self.regs[BLIT_DST_HI]<<16)
            w,h,c=self.regs[BLIT_W],self.regs[BLIT_H],self.regs[BLIT_COLOR]
            assert self.regs[BLIT_OP]==1 and 1<=w<=854 and 1<=h<=480 and 0<=c<=255
            self.starts.append((base,w,h,c));self.busy=5
            if self.timeout:return
            if self.error:self.sticky=2;return
            for y in range(h):
                for x in range(0,w,2):
                    word=base+y*427+x//2
                    self.check_word(word)
                    prior=self.writes.get(word,self.original(word))
                    self.writes[word]=(c<<8)|(c if x+1<w else prior&255)
            return
        raise AssertionError(f'unexpected hardware write {address:04x}')
def expected(machine,case):
    x,y,w,h,c=case
    out={}
    if w>32767 or h>32767 or c>255:return 1,out
    x0,y0,x1,y1=max(x,0),max(y,0),min(x+w,854),min(y+h,480)
    if x0>=x1 or y0>=y1:return 0,out
    if not machine.native:return 2,out
    if machine.target not in (0,1) or machine.active not in (0,1,2) or machine.target==machine.active:return 2,out
    if machine.force_busy:return 3,out
    # An injected DMA failure can leave the CPU edge on the *back*
    # surface modified. The driver must still never publish it.
    # This oracle injects DMA failure before its first data write.
    if machine.error or machine.timeout:
        if x0%2:
            for yy in range(y0,y1):
                word=machine.base+yy*427+x0//2
                out[word]=(machine.original(word)&0xff00)|c
        return (5 if machine.timeout else 4),out
    for yy in range(y0,y1):
        for xx in range(x0,x1):
            word=machine.base+yy*427+xx//2
            prior=out.get(word,machine.original(word))
            out[word]=((c<<8)|(prior&255)) if xx%2==0 else ((prior&0xff00)|c)
    return 0,out
def main():
    rng=random.Random(0x854)
    cases=[
       ((0,0,854,480,0x37),0,2,{}),((853,479,1,1,0x9a),1,0,{}),
       ((852,479,1,1,0xab),0,1,{}),((505,9,4,2,0x12),0,2,{}),
       ((511,9,4,2,0x65),1,0,{}),((-3,-2,11,8,0x98),1,2,{}),
       ((853,479,32767,32767,0x22),1,0,{}),((32767,32767,32767,32767,0),0,2,{}),
       ((-32768,0,32767,480,0),0,2,{}),((0,0,0,5,0),1,0,{}),
       ((0,0,0,5,256),0,2,{}),((0,0,65535,5,0),0,2,{}),
       ((0,0,1,1,0x80),0,0,{}),((0,0,1,1,0x80),2,0,{}),
       ((0,0,1,1,0x80),0,7,{}),((0,0,1,1,0x80),0,2,{'native':False}),
       ((3,15,4,2,0x80),0,2,{'busy':True}),
       ((4,15,4,2,0x80),0,2,{'error':True}),
       ((3,15,4,2,0x80),1,0,{'error':True}),
       ((3,15,4,2,0x80),0,2,{'timeout':True}),
    ]
    for _ in range(50):
        cases.append(((rng.randrange(-50,900),rng.randrange(-50,530),rng.randrange(40),rng.randrange(30),rng.randrange(256)),rng.randrange(2),2,{}))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=d/'fill.asm'
        src.write_text('@GFX_TEST_DONE\nD=A\n@13720\nM=D\n@GFX_NATIVE_FILL\n0;JMP\n(GFX_TEST_DONE)\n@GFX_TEST_DONE\n0;JMP\n'+
         (ROOT/'Software/os/graphics_native_clip.asm').read_text()+'\n'+(ROOT/'Software/os/graphics_native_fill.asm').read_text())
        out=d/'fill.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(src),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        count=0;changed=0;max_steps=0
        for case,target,active,flags in cases:
            cpu=GraphicsMachine(target,active,**flags)
            cpu.ram[13700:13705]=[x&65535 for x in case]
            cpu.ram[13721]=target;cpu.ram[13722]=active
            status,words=expected(cpu,case)
            for i in range(6000000 if cpu.timeout else 200000):
                cpu.step(rom[cpu.pc])
                if cpu.pc==6:break
            else:raise AssertionError(('timeout',case,cpu.pc))
            assert cpu.ram[13723]==status,(case,flags,status,cpu.ram[13723])
            assert cpu.writes==words,(case,flags,len(words),len(cpu.writes))
            assert cpu.ram[13700:13705]==[x&65535 for x in case]
            assert cpu.ram[13721:13723]==[target,active]
            assert cpu.bank==cpu.initial_bank
            if status in (1,2,3) or not words and status==0:assert not cpu.io,(case,status,cpu.io)
            count+=1;changed+=len(words);max_steps=max(max_steps,i+1)
        print(f'PASS actual guest FILL assembly {count} cases, {changed} independently compared changed words, max {max_steps} retired instructions')
if __name__=='__main__':main()

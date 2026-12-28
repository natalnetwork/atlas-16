#!/usr/bin/env python3
"""Actual cursor guest with bounded independent bank/descriptor oracle."""
from pathlib import Path
import subprocess,tempfile,sys
from hack_ref import Hack
from atlas_desktop_cursor_asm import cursor_asm,cursor_words
ROOT=Path(__file__).resolve().parents[1]
class M(Hack):
    def __init__(self,cap=0xc016,fail=-1):
        super().__init__();self.bank=0x8123;self.cap=cap;self.fail=fail;self.mem={};self.regs=[0]*6;self.live=[0]*6;self.commits=[];self.writes=[]
    def read(self,a):
        if a==0x6107:return self.cap
        if a==0x6430:return self.bank
        if 0x7000<=a<0x8000:
            assert self.bank==192
            off=a-0x7000
            return self.mem.get(off,0xffff)^(1 if off==self.fail else 0)
        return super().read(a)
    def write(self,a,v):
        if a==0x6430:self.bank=v;return
        if 0x7000<=a<0x8000:
            assert self.bank==192 and a<0x7080 and self.live[4]==0
            self.mem[a-0x7000]=v;self.writes.append((a,v));return
        if 0x6100<=a<=0x6105:self.regs[a-0x6100]=v;return
        if a==0x6106:
            assert v==0xc016
            self.live=self.regs[:];self.commits.append(tuple(self.live));return
        assert 14085<=a<=14092,(a,v)
        return super().write(a,v)
def main():
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);source=d/'cursor.asm';out=d/'cursor.hack'
        # Three entry wrappers, 8 words each; trusted return in 14087.
        source.write_text(''.join(f'@DONE_{i}\nD=A\n@14087\nM=D\n@{name}\n0;JMP\n(DONE_{i})\n@DONE_{i}\n0;JMP\n' for i,name in enumerate(['GFX_CURSOR_INIT','GFX_CURSOR_UPDATE','GFX_CURSOR_HIDE']))+cursor_asm())
        subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(source),'-o',str(out)],check=True)
        rom=[int(x,2) for x in out.read_text().splitlines()]
        def run(m,which):
            m.pc=which*8
            for _ in range(10000):
                m.step(rom[m.pc])
                if m.pc==which*8+6:return
            raise AssertionError('timeout')
        m=M();run(m,0);assert m.ram[14088]==1 and m.bank==0x8123
        assert len(m.writes)==128 and [m.mem[i] for i in range(128)]==cursor_words()
        assert m.live==[0,0,0,12,0,0xe3]
        m.ram[14076:14079]=[853,479,1];run(m,1)
        assert m.live==[853,479,0,12,1,0xe3]
        n=len(m.commits);run(m,1);assert len(m.commits)==n
        m.ram[14076:14079]=[0,0,1];run(m,1);assert m.live[:2]==[0,0] and m.live[4]==1
        m.ram[14078]=0;run(m,1);assert m.live[4]==0
        m.ram[14078]=1;run(m,1);run(m,2);assert m.live[4]==0 and m.ram[14091]==0
        n=len(m.commits);run(m,2);assert len(m.commits)==n
        assert len(m.writes)==128 and m.bank==0x8123
        for bad in (M(0),M(0xc015),M(fail=17)):
            run(bad,0);assert bad.ram[14088]==0 and bad.bank==0x8123 and bad.live[4]==0
            n=len(bad.commits);bad.ram[14078]=1;run(bad,1);assert len(bad.commits)==n
            if bad.fail<0:assert not bad.writes and not bad.commits
        print(f'PASS actual assembled native cursor {len(rom)} words, 128 checked tile words, atomic moves/hide, no unsupported writes, bank restoration')
if __name__=='__main__':main()

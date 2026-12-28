#!/usr/bin/env python3
"""Real guest assembly against independent Hack oracle and reference pointer."""
from pathlib import Path
import random,subprocess,sys,tempfile
from hack_ref import Hack
from atlas_desktop_pointer import Pointer
from atlas_desktop_layout import HIT_REGIONS
from atlas_desktop_input_asm import input_asm
ROOT=Path(__file__).resolve().parents[1]
IDS={name:i+1 for i,(name,*_) in enumerate(HIT_REGIONS)}
class Machine(Hack):
    def __init__(self):
        super().__init__();self.reads=[];self.values={};self.meta=[]
    def read(self,a):
        if a in (0x6440,0x6441,0x6442,0x6443):
            self.reads.append(a)
            return self.meta.pop(0) if a==0x6443 else self.values[a]
        return super().read(a)
    def write(self,a,v):
        assert 14056<=a<=14081,('unexpected write',a)
        super().write(a,v)
def main():
    # Independent points, including boundary, disconnect, invalid and torn samples.
    cases=[]
    for name,x,y,w,h in HIT_REGIONS:
        for xx,yy in [(x,y),(x+w-1,y+h-1),(x-1,y),(x+w,y),(x,y+h)]:
            if 0<=xx<854 and 0<=yy<480:
                cases.extend([(xx,yy,0x8000,0xc001,0xc001),(xx,yy,0x8001,0xc002,0xc002),(xx,yy,0x8000,0xc003,0xc003)])
    cases.extend([(60,100,0x8001,0xc001,0xc001),(60,190,0x8001,0xc002,0xc002),
        (60,100,0x8001,0xc003,0xc003),(60,100,0x8000,0xc004,0xc004),
        (60,100,0x8001,0xc005,0xc005),(60,100,0x8000,0xc006,0xc007),
        (60,100,0x8001,0xc008,0xc008),(60,100,0x8000,0xc009,0xc009)])
    cases.extend([(60,100,0x8000,0xc010,0xc010),(60,100,0x8001,0xc011,0xc011),
        (60,100,0x8000,0xc011,0xc012),(60,100,0x8000,0xc012,0xc012),
        (60,100,0x8001,0xc013,0xc013),(60,100,0x8000,0xc013,0x8000),
        (60,100,0x8000,0xc014,0xc014)])
    cases.extend([(60,100,0x8000,0xc020,0xc020),(60,100,0x8001,0xc021,0xc021),
        (60,100,0x8000,0xc023,0xc023),(60,100,0x8001,0xc024,0xc024),(60,100,0x8000,0xc025,0xc025),
        (60,100,0x8000,0xffff,0xffff),(60,100,0x8001,0xc000,0xc000),(60,100,0x8000,0xc001,0xc001)])
    rng=random.Random(0xa716)
    points=[(x+w//2,y+h//2) for _,x,y,w,h in HIT_REGIONS]+[(853,479),(854,0),(0,480),(65535,10),(0,0)]
    for n in range(3000):
        x,y=rng.choice(points);b=rng.choice([0x8000,0x8001,0x8001,0x8000,0x8002,0,0x8010,1])
        meta=rng.choice([0xc000+(n%16384)]*8+[0,0x8000])
        end=meta if rng.randrange(11) else meta^1
        cases.append((x,y,b,meta,end))
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);src=p/'mouse.asm';out=p/'mouse.hack'
        # Wrapper returns at PC=6 or PC=14, never loops the routines.
        src.write_text('@INIT_DONE\nD=A\n@14070\nM=D\n@GFX_DESKTOP_INPUT_INIT\n0;JMP\n(INIT_DONE)\n@INIT_DONE\n0;JMP\n@POLL_DONE\nD=A\n@14070\nM=D\n@GFX_DESKTOP_INPUT_POLL\n0;JMP\n(POLL_DONE)\n@POLL_DONE\n0;JMP\n'+input_asm()+'\n'+(ROOT/'Software/os/desktop_mouse_sample.asm').read_text())
        subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(src),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        m=Machine();ref=Pointer();steps=0;previous=None
        def execute(start,done):
            nonlocal steps
            m.pc=start
            for _ in range(1000):
                m.step(rom[m.pc]);steps+=1
                if m.pc==done:return
            raise AssertionError(('routine timeout',m.pc))
        execute(0,6)
        assert m.ram[14071:14079]==[0,0,0,0,0,427,240,0]
        for x,y,b,meta,end in cases:
            m.reads.clear();m.values={0x6440:x,0x6441:y,0x6442:b};m.meta=[meta,end]
            coherent=meta&0xc000==0xc000 and meta==end
            transient=meta&0xc000==0xc000 and end&0xc000==0xc000 and meta!=end
            if coherent:
                if ref.connected and previous is not None and ((meta-previous)&0x3fff)>1:
                    ref.sample(-1,0,0) # unseen reports may conceal a drag or disconnect
                event=ref.sample(x,y,b)
                previous=meta if ref.connected else None
            elif transient:event=None
            else:event=ref.sample(-1,0,0);previous=None
            execute(8,14)
            result=[IDS.get(event,0),int(ref.connected),int(ref.down),int(ref.armed),IDS.get(ref.pressed,0),ref.x,ref.y,int(ref.connected)]
            assert m.ram[14071:14079]==result,((x,y,b,hex(meta),hex(end)),m.ram[14071:14079],result)
            expected=[0x6443,0x6440,0x6441,0x6442,0x6443] if meta&0xc000==0xc000 else [0x6443]
            assert m.reads==expected,m.reads
        execute(0,6);assert m.ram[14071:14079]==[0,0,0,0,0,427,240,0]
        print(f'PASS actual assembled desktop input {len(cases)} samples, {steps} instructions, {len(rom)} words; torn snapshots and semantic regions')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Assembled ownership bootstrap with independent ordered MMIO oracle."""
from pathlib import Path
import sys, tempfile, subprocess
from hack_ref import Hack
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
from hackasm import first_pass
MODE,MODE_STATUS=0x6084,0x6085
VGA_MODE,VGA_LO,VGA_HI,VGA_COMMIT,VGA_STATUS=0x6001,0x6002,0x6003,0x6006,0x6007
IRQ_CTRL,IRQ_PENDING,IRQ_ACK,IRQ_STATUS=0x6470,0x6472,0x6473,0x6474
BLIT_BUSY=0x620a
class InitMachine(Hack):
    def __init__(self,front,graphics,**faults):
        super().__init__(); self.hw_front=front;self.graphics=graphics;self.faults=faults
        self.mode_requested=False;self.mode_confirmed=False;self.mode_reads=0
        self.old_mode_reads=0;self.old_blit_reads=0;self.old_vga_reads=0
        self.commit=False;self.commit_reads=0;self.acked=False;self.shadow={};self.acks=0;self.events=0;self.event_reads=0
        self.mmio_writes=[];self.ram[13722]=front;self.ram[13747]=0;self.ram[13744]=1
    def flag(self,k):return self.faults.get(k,False)
    def read(self,a):
        if a==IRQ_CTRL:return int(self.flag('irq'))
        if a==IRQ_STATUS:return int(self.flag('isr'))
        if a==MODE_STATUS:
            if self.flag('unsupported'):return 0
            if not self.mode_requested:
                self.old_mode_reads+=1
                return 0x8000|int(self.flag('old_mode_timeout') or (self.flag('old_busy') and self.old_mode_reads<5))|(4 if self.graphics else 0)
            self.mode_reads+=1
            if self.flag('mode_timeout') or self.mode_reads<4:return 0x8001
            if self.flag('mode_reject'):return 0x8002
            if self.flag('wrong_mode'):return 0x8004
            self.mode_confirmed=True;self.graphics=False
            if self.flag('final_mode_error') and self.events>=2:return 0x8004
            return 0x8000
        if a==BLIT_BUSY:
            self.old_blit_reads+=1
            return int(self.flag('blit_timeout') or (self.flag('old_busy') and self.old_blit_reads<4))
        if a==VGA_STATUS:
            if not self.commit:
                self.old_vga_reads+=1
                return int(self.flag('old_vga_timeout') or (self.flag('old_busy') and self.old_vga_reads<4))
            self.commit_reads+=1
            if self.flag('vga_timeout') or self.commit_reads<4:return 1
            self.acked=True;self.hw_front=2
            return 4 if self.flag('vga_reject') else 0
        if a==IRQ_PENDING:
            assert self.acked and self.acks>=1 and not self.flag('vga_reject')
            self.event_reads+=1
            if self.flag('vblank_timeout') or self.event_reads<5:return 0
            self.events+=1;return 8
        assert a<0x4000,hex(a)
        return super().read(a)
    def write(self,a,v):
        v&=65535
        if a<0x4000:
            assert a in (13722,13744,13745,13746,13747,13748,13749,13750,13751,13752,13753),a
            if a==13722 and v==2:assert self.events==2 and self.mode_confirmed and self.acked and not self.graphics and not self.flag('final_mode_error')
            if a==13747 and v==0:assert self.ram[13722]==2 and self.events==2
            return super().write(a,v)
        assert self.ram[13722]==3 and self.ram[13747]==1 and self.ram[13744]==0
        assert not any(self.flag(k) for k in ('unsupported','irq','isr'))
        self.mmio_writes.append((a,v))
        if a==MODE:
            assert v==0 and not self.mode_requested and not self.flag('old_mode_timeout')
            if self.flag('old_busy'):assert self.old_mode_reads>=5
            self.mode_requested=True;return
        if a in (VGA_MODE,VGA_LO,VGA_HI):
            assert self.mode_confirmed and not self.commit and not any(self.flag(k) for k in ('blit_timeout','old_vga_timeout'))
            if self.flag('old_busy'):assert self.old_blit_reads>=4 and self.old_vga_reads>=4
            self.shadow[a]=v;return
        if a==VGA_COMMIT:
            assert v==1 and self.mode_confirmed and not self.commit and self.shadow=={VGA_MODE:1,VGA_LO:0,VGA_HI:0}
            self.commit=True;return
        if a==IRQ_ACK:
            assert self.acked and not self.flag('vga_reject') and v==8 and self.acks==self.events
            self.acks+=1;self.event_reads=0;return
        raise AssertionError(f'unexpected MMIO write {a:04x}')
def main():
    cases=[(0,True,{},0),(1,True,{},0),(2,False,{},0),(1,True,{'old_busy':True},0)]
    for fault,status in [('unsupported',2),('irq',2),('isr',2),('mode_reject',4),('wrong_mode',4),('vga_reject',4),('final_mode_error',4),('old_mode_timeout',5),('mode_timeout',5),('blit_timeout',5),('old_vga_timeout',5),('vga_timeout',5),('vblank_timeout',5)]:
        cases.append((1,True,{fault:True},status))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=d/'init.asm'; out=d/'init.hack'
        wrapper='@DONE\nD=A\n@13745\nM=D\n@GFX_NATIVE_INIT\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'
        init=ROOT/'Software/os/graphics_native_init.asm'
        assert init.exists(),'native graphics initialization is not implemented'
        source=wrapper+init.read_text()+'\n'+(ROOT/'Software/os/graphics_native_present.asm').read_text()
        src.write_text(source);labels=first_pass(source.splitlines())
        subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(src),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        maxsteps=0
        for front,graphics,flags,expected in cases:
            cpu=InitMachine(front,graphics,**flags)
            for steps in range(5_000_000 if expected==5 else 10000):
                cpu.step(rom[cpu.pc])
                if cpu.pc==labels['DONE']:break
            else:raise AssertionError(('timeout',flags,cpu.pc))
            assert cpu.ram[13746]==expected,(flags,cpu.ram[13746],expected)
            assert cpu.ram[13744]==0
            assert (cpu.ram[13722],cpu.ram[13747])==((2,0) if expected==0 else (3,1)),flags
            if not expected:assert cpu.hw_front==2 and cpu.events==2 and cpu.acks==2 and not cpu.graphics
            if expected==2:assert not cpu.mmio_writes
            maxsteps=max(maxsteps,steps+1)
        print(f'PASS native graphics warm/cold init {len(cases)} assembled guest cases, max {maxsteps} retired instructions; ownership is fail-closed')
if __name__=='__main__':main()

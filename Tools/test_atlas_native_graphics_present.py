#!/usr/bin/env python3
"""Trusted native presentation subroutine (guest ISA + independent MMIO oracle)."""
from pathlib import Path
import subprocess,tempfile,sys
from hack_ref import Hack
ROOT=Path(__file__).resolve().parents[1]
VGA_MODE,VGA_LO,VGA_HI,VGA_COMMIT,VGA_STATUS=0x6001,0x6002,0x6003,0x6006,0x6007
MODE_COMMAND,MODE_STATUS=0x6084,0x6085
IRQ_CTRL,IRQ_PENDING,IRQ_ACK,IRQ_STATUS=0x6470,0x6472,0x6473,0x6474
BLIT_BUSY=0x620a
class PresentMachine(Hack):
    def __init__(self,target,front,flag=1,*,native=True,irq=False,in_service=False,busy=False,mode_busy=False,blit_busy=False,vga_error=False,vga_timeout=False,
                 no_vblank=False,mode_error=False,mode_timeout=False,graphics=False):
        super().__init__();self.target=target;self.front=front;self.flag=flag
        self.native=native;self.irq=irq;self.in_service=in_service;self.initial_busy=busy;self.mode_busy=mode_busy;self.blit_busy=blit_busy
        self.vga_error=vga_error;self.vga_timeout=vga_timeout;self.no_vblank=no_vblank
        self.mode_error=mode_error;self.mode_timeout=mode_timeout;self.graphics=graphics
        self.writes=[];self.shadow={};self.vga_committed=False;self.vga_reads=0
        self.acknowledged=False;self.vblank_reads=0;self.vblank_clears=0;self.events_seen=0
        self.mode_requested=False;self.mode_reads=0
    def read(self,a):
        if a==IRQ_CTRL:return int(self.irq)
        if a==IRQ_STATUS:return int(self.in_service)
        if a==BLIT_BUSY:return int(self.blit_busy)
        if a==VGA_STATUS:
            if not self.vga_committed:return int(self.initial_busy)
            self.vga_reads+=1
            if self.vga_timeout or self.vga_reads<5:return 1
            self.acknowledged=True
            return 4 if self.vga_error else 0
        if a==IRQ_PENDING:
            assert self.acknowledged
            if self.no_vblank:return 0
            self.vblank_reads+=1
            if self.vblank_reads<7:return 0
            self.events_seen+=1;return 8
        if a==MODE_STATUS:
            if not self.native:return 0
            if not self.mode_requested:return 0x8000|(4 if self.graphics else 0)|int(self.mode_busy)
            self.mode_reads+=1
            if self.mode_timeout or self.mode_reads<5:return 0x8001
            return 0x8002 if self.mode_error else 0x8004
        return super().read(a)
    def write(self,a,v):
        v&=65535
        if a<0x4000:
            assert a in (13722,13744,13745,13746,13747,13748,13749,13750,13751,13752,13753),f'unknown scratch {a}'
            return super().write(a,v)
        self.writes.append((a,v))
        assert self.native and not self.irq and not self.in_service and not self.blit_busy and not self.mode_busy and self.flag==1
        assert self.target in (0,1) and self.front in (0,1,2) and self.target!=self.front
        if a in (VGA_MODE,VGA_LO,VGA_HI):
            assert not self.vga_committed and not self.initial_busy
            self.shadow[a]=v;return
        if a==VGA_COMMIT:
            assert v==1 and not self.initial_busy and self.shadow=={VGA_MODE:1,VGA_LO:0,VGA_HI:4 if self.target==0 else 8}
            assert not self.vga_committed;self.vga_committed=True;return
        if a==IRQ_ACK:
            assert self.acknowledged and not self.vga_error and v==8
            self.vblank_clears+=1;self.vblank_reads=0;return
        if a==MODE_COMMAND:
            assert self.acknowledged and self.events_seen>=2 and self.vblank_clears>=2
            assert v==1;self.mode_requested=True;return
        raise AssertionError(f'unknown MMIO write {a:04x}')
def main():
    cases=[(0,2,1,{},0,0),(1,0,1,{'graphics':True},0,1),(0,1,1,{'graphics':True},0,0),
           (0,0,1,{},1,0),(2,0,1,{},1,0),(0,3,1,{},1,3),(0,2,0,{},1,2),(0,2,2,{},1,2),
           (0,2,1,{'native':False},2,2),(0,2,1,{'irq':True},2,2),(0,2,1,{'busy':True},3,2),
           (0,2,1,{'in_service':True},2,2),(0,2,1,{'mode_busy':True},3,2),(0,2,1,{'blit_busy':True},3,2),
           (0,2,1,{'vga_error':True},4,3),(1,0,1,{'vga_timeout':True},5,3),
           (0,2,1,{'no_vblank':True},5,3),(0,2,1,{'mode_error':True},4,3),
           (0,2,1,{'mode_timeout':True},5,3)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);asm=d/'present.asm'
        asm.write_text('@GFX_TEST_DONE\nD=A\n@13745\nM=D\n@GFX_NATIVE_PRESENT\n0;JMP\n(GFX_TEST_DONE)\n@GFX_TEST_DONE\n0;JMP\n'+(ROOT/'Software/os/graphics_native_present.asm').read_text())
        out=d/'present.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        maxsteps=0
        for target,front,flag,flags,result,expected_front in cases:
            cpu=PresentMachine(target,front,flag,**flags)
            cpu.ram[13721:13723]=[target,front];cpu.ram[13744]=flag
            for i in range(5000000 if any(flags.get(k) for k in ('vga_timeout','no_vblank','mode_timeout')) else 10000):
                cpu.step(rom[cpu.pc])
                if cpu.pc==6:break
            else:raise AssertionError(('timeout',flags,cpu.pc))
            assert cpu.ram[13746]==result and cpu.ram[13722]==expected_front,(flags,result,cpu.ram[13746],expected_front,cpu.ram[13722])
            assert cpu.ram[13721]==target
            assert cpu.ram[13744]==(0 if cpu.vga_committed else flag)
            if result in (1,2,3):assert not cpu.writes
            if result==0:assert cpu.mode_requested and cpu.events_seen==2 and cpu.vblank_clears==2
            maxsteps=max(maxsteps,i+1)
        print(f'PASS actual guest native present assembly {len(cases)} cases, max {maxsteps} retired instructions, preflight/order/revoke semantics')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Trusted queue executor + real assembled stage/fill/present, model checks."""
from pathlib import Path
import subprocess,struct,tempfile,sys
from hack_ref import Hack
from atlas_api_rom import enable_graphics_stage
from test_atlas_graphics_api import v2,push,CLEAR,RECT,PRESENT,HALT
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
from hackasm import first_pass
A,B,SPAN=0x40000,0x80000,204960
class ExecutionModel(Hack):
    def __init__(self,error_at=0):
        super().__init__();self.front=2;self.bank=0x400b;self.mmio={};self.writes={};self.starts=0;self.error_at=error_at
        self.failed=0;self.busy=0;self.request=False;self.acks=0;self.mode=False;self.events=0
        self.ram[13722]=2
    def allowed(self,word):
        allowed=B if self.front==0 else A
        assert allowed<=word<allowed+SPAN,f'write/read outside back: {word:06x}, front={self.front}'
    def read(self,address):
        if address==0x6085:return 0x8004 if self.mode else 0x8000
        if address==0x6430:return self.bank
        if address==0x620a:
            if self.busy:self.busy-=1;return 1
            return self.failed
        if address==0x6007:return 0
        if address in (0x6470,0x6474):return 0
        if address==0x6472:return 8
        if 0x7000<=address<=0x7fff:
            word=((self.bank&0x3fff)<<12)+(address-0x7000)
            self.allowed(word);return self.writes.get(word,0xdead)
        return super().read(address)
    def write(self,address,value):
        value&=65535
        if address<0x4000:return super().write(address,value)
        if address==0x6430:self.bank=value;return
        if 0x7000<=address<=0x7fff:
            assert not self.bank&0x4000
            word=((self.bank&0x3fff)<<12)+(address-0x7000)
            self.allowed(word);self.writes[word]=value;return
        if address in (0x6202,0x6203,0x6204,0x6205,0x6206,0x6208,0x6001,0x6002,0x6003):
            self.mmio[address]=value;return
        if address==0x6209:
            self.starts+=1;self.busy=3
            if self.error_at==self.starts:self.failed=2;return
            self.failed=0
            base=self.mmio[0x6202]|(self.mmio[0x6203]<<16)
            w,h,c=self.mmio[0x6204],self.mmio[0x6205],self.mmio[0x6206]
            assert self.mmio[0x6208]==1
            for y in range(h):
                for x in range(0,w,2):
                    word=base+y*427+x//2;self.allowed(word);old=self.writes.get(word,0xdead)
                    self.writes[word]=(c<<8)|(c if x+1<w else old&255)
            return
        if address==0x6006:
            assert self.mmio[0x6001]==1 and self.mmio[0x6002]==0 and not self.failed and not self.busy
            self.front={4:0,8:1}[self.mmio[0x6003]];self.request=True;self.acks=0;return
        if address==0x6473:
            assert self.request and value==8;self.acks+=1;return
        if address==0x6084:
            assert self.request and self.acks==2 and value==1;self.mode=True;self.events+=1;return
        raise AssertionError(f'unknown MMIO {address:04x}')
def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);stage=enable_graphics_stage((ROOT/'Software/os/atx.asm').read_text(),(ROOT/'Software/os/atx_graphics_stage.asm').read_text())
        src=d/'execute.asm'
        src.write_text('''@STAGED
D=A
@9216
M=D
@ATX_RUN
0;JMP
(STAGED)
@DONE
D=A
@13762
M=D
@GFX_NATIVE_EXECUTE
0;JMP
(DONE)
@DONE
0;JMP
'''+stage+'\n'+'\n'.join((ROOT/'Software/os'/n).read_text() for n in ('graphics_native_clip.asm','graphics_native_fill.asm','graphics_native_present.asm','graphics_native_execute.asm')))
        labels=first_pass(src.read_text().splitlines());out=d/'execute.hack'
        subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(src),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        def execute(cpu,raw):
            cpu.ram[44]=12;cpu.ram[131]=len(raw);cpu.ram[4096:6144]=struct.unpack('<2048H',raw.ljust(4096,b'\0'))
            cpu.pc=0
            for _ in range(1500000):
                cpu.step(rom[cpu.pc])
                if cpu.pc==labels['DONE']:break
            else:raise AssertionError('executor timeout')
            return tuple(cpu.ram[9217:9221])
        good=v2(CLEAR+RECT+PRESENT+HALT)
        cpu=ExecutionModel();r=execute(cpu,good)
        assert r[0:3]==(1,42,0) and cpu.front==0 and cpu.ram[13722]==0 and cpu.events==1
        assert cpu.ram[13960]==0 and cpu.ram[13963]==0
        assert len(cpu.writes)==SPAN and cpu.writes[A]==0x0303
        # RECT x=-2,width5 clips to x=0..2. Color E0, y100, four rows.
        for yy in range(100,104):
            assert cpu.writes[A+yy*427]==0xe0e0 and cpu.writes[A+yy*427+1]==0xe003
        snapshot=cpu.writes.copy();starts=cpu.starts
        assert execute(cpu,v2(CLEAR+RECT+HALT))[0]==7 and cpu.front==0 and cpu.events==1 and cpu.writes==snapshot and cpu.starts==starts
        assert execute(cpu,v2(HALT))[0:3]==(1,42,0) and cpu.starts==starts and cpu.events==1
        assert execute(cpu,good)[0:3]==(1,42,0) and cpu.front==1 and cpu.events==2
        assert all(cpu.writes[k]==v for k,v in snapshot.items()) and len(cpu.writes)==2*SPAN
        err=ExecutionModel(error_at=2)
        assert execute(err,good)==(7,0,0,0) and err.front==2 and err.events==0 and err.ram[13963]==0
        assert err.ram[13744]==0 and err.bank==0x400b
        print('PASS actual interpreter/driver executor: successful A/B, fault discards, empty batch, injected DMA error, old front unchanged')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Experimental full boot linker, actual assembled RUN and ownership oracle."""
from pathlib import Path
import hashlib,tempfile,struct,sys
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atlas_graphics_execute import ExecutionModel, A, B, SPAN
from test_atlas_native_graphics_init import InitMachine
from test_atlas_graphics_api import v2,push,CLEAR,RECT,PRESENT,HALT
from test_atlas_program import image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_python import compile_source
BASELINES=[
 ({},'7d7ef8230f1dcc792b5f55ce249d58978940dc942899ed14f4dd7a7a0046fc3c'),
 ({'shell_run':True},'f5082fd1a1cca598938fa212ff7abecc5ba8a9c0d5d71061ccbcc430fced6255'),
 ({'api':True,'shell_run':True},'2c77cb17e4981a1d734d5ac590acc226768ea12828463adf424eb1078f26d31c'),
 ({'display720':True},'2fad78cf8ff64b4cb853a9692003e40148f347fa9db4c9b3dc28ccd4370f161b')]
class ShellModel(ExecutionModel):
    def __init__(self,labels,*,native=True,quarantine=False,irq=True,mask=4,vector_ok=True,service=False,error_at=0):
        super().__init__(error_at);self.native=native;self.irq=irq;self.mask=mask;self.vector=labels['TIMER_ISR'] if vector_ok else 1;self.service=service
        self.ram[13747]=int(quarantine);self.ram[13722]=3 if quarantine else 2
    def read(self,a):
        if a==0x6085 and not self.native:return 0
        if a==0x6470:return int(self.irq)
        if a==0x6471:return self.mask
        if a==0x647a:return self.vector
        if a==0x6474:return int(self.service)
        return super().read(a)
    def write(self,a,v):
        assert a!=0x6470,'trusted timer must not be globally disabled during graphics'
        return super().write(a,v)
def main():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        for i,(kwargs,expected) in enumerate(BASELINES):
            d=p/f'base{i}';build_boot(d,**kwargs)
            assert hashlib.sha256((d/'atlas_boot.hack').read_bytes()).hexdigest()==expected,kwargs
        d=p/'gfx';build_boot(d,graphics_api=True)
        rom=[int(w,16) for w in (d/'atlas_boot.hex').read_text().splitlines()]
        labels=first_pass((d/'atlas_boot.asm').read_text().splitlines())
        # Boot hook before banner or ready publication (both native and Classic).
        for flags in ({},{'unsupported':True},{'mode_reject':True}):
            m=InitMachine(1,True,**flags);m.pc=labels['BANNER']
            for _ in range(20000):
                m.step(rom[m.pc])
                if m.pc==labels['GFX_BOOT_DONE']:break
            else:raise AssertionError('init hook missing/timeout')
            assert m.ram[16]==0
            assert (m.ram[13722],m.ram[13747])==((3,1) if flags else (2,0))
        good=v2(CLEAR+RECT+PRESENT+HALT)
        bad=v2(CLEAR+RECT+HALT)
        basic=image([(1,42),(0,0)])
        def run(m,raw,*,output=False):
            m.ram[44]=12;m.ram[131]=len(raw);m.ram[4096:6144]=struct.unpack('<2048H',raw.ljust(4096,b'\0'))
            m.ram[188]=0;m.pc=labels['SHELL_RUN_START']
            terminal=labels['SHELL_POST_CHAR'] if output else labels['SHELL_START_OUTPUT']
            for _ in range(2_000_000):
                m.step(rom[m.pc])
                if m.pc==terminal:break
            else:raise AssertionError(('shell RUN timeout',m.pc))
            return m.ram[188],tuple(m.ram[9217:9221])
        cpu=ShellModel(labels)
        r=run(cpu,good); assert r==(19,(1,42,0,(len(good)-16)//4)) and cpu.front==0 and cpu.events==1 and len(cpu.writes)==SPAN
        assert cpu.irq and cpu.ram[13722]==0
        snapshot=cpu.writes.copy()
        assert run(cpu,bad)==(46,(7,0,0,0)) and cpu.events==1 and cpu.writes==snapshot
        assert run(cpu,basic)==(19,(1,42,0,2)) and cpu.events==1
        app=compile_source((ROOT/'Software/sdk/GFXDEMO.py').read_text(),graphics=True)
        result=run(cpu,app,output=True)
        assert result[1][0:3]==(1,42,12) and cpu.front==1 and cpu.events==2
        assert all(cpu.writes[k]==v for k,v in snapshot.items())
        # Failure cases must not begin drawing or publish a result.
        for kwargs in ({'native':False},{'quarantine':True},{'mask':12},{'vector_ok':False},{'service':True}):
            m=ShellModel(labels,**kwargs)
            assert run(m,good)==(46,(7,0,0,0)),kwargs
            assert not m.writes and m.events==0 and m.ram[13963]==0
        m=ShellModel(labels,error_at=2)
        assert run(m,good)==(46,(7,0,0,0)) and m.events==0
        assert m.ram[13963]==0 and m.ram[13744]==0
        m=ShellModel(labels,irq=False,mask=255,vector_ok=False)
        assert run(m,good)==(19,(1,42,0,(len(good)-16)//4)) and m.events==1
        for kwargs,cap,width,height in [({},3,854,480),({'native':False},1,0,0),({'quarantine':True},1,0,0)]:
            for service,value in [(1,257),(3,cap),(5,width),(6,height)]:
                m=ShellModel(labels,**kwargs)
                raw=v2([(18,service),(0,0)])
                assert run(m,raw)==(19,(1,value,0,2)),(kwargs,service)
                assert not m.writes and m.events==0
        # Explicit MODE GRAPHICS must not re-expose an uncertain front.
        for quarantine,front,expected in [(True,3,44),(False,3,44),(False,0,10)]:
            m=ShellModel(labels,quarantine=quarantine);m.ram[13722]=front
            m.pc=labels['SHELL_MODE_GRAPHICS']
            # The model records a MODE request without simulating the
            # normal shell scheduler; quarantine runs must never request it.
            if expected==44:
                for _ in range(2000):
                    m.step(rom[m.pc])
                    if m.pc==labels['SHELL_START_OUTPUT']:break
                else:raise AssertionError('MODE quarantine path timeout')
                assert m.ram[188]==44 and not m.mode
            else:
                for _ in range(2000):
                    if m.a==0x6084 and rom[m.pc]==0xe308:break
                    m.step(rom[m.pc])
                # A permitted front reaches MODE command. Model asserts
                # the presentation call order, so do not step the store.
                else:raise AssertionError('valid MODE never requested')
        print(f'PASS opt-in assembled graphics ROM {len(rom)} words: four byte-identical baseline profiles, three boot paths, RUN success/failure, deferred publication, timer contract, dynamic queries')
if __name__=='__main__':main()

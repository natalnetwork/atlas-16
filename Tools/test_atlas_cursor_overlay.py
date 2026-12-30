"""Actual linked common and relocated cursor init, independent tile oracle."""
import argparse,struct
from pathlib import Path
from hack_ref import Hack
from test_atlas_cursor_compact import CompactMachine
from atlas_desktop_cursor_asm import cursor_words
from package_atlas_dir_glob import profile_source
from atlas_gui_reuse_banked import build as baseline
from atlas_instruction_image import sha

class Machine(CompactMachine):
    def __init__(self,img,l,sel,cap,fail):
        super().__init__(cap,fail)
        self.rom=struct.unpack(f'<{len(img)//2}H',img);self.l=l;self.sel=sel;self.switches=[]
        self.irq=0;self.irq_mask=4;self.bad_restore=False;self.bad_enter=False;self.d=0x9abc
    def read(self,a):
        if a==25760:return self.sel
        if a==0x6470:return self.irq
        if a==0x6471:return self.irq_mask
        if a==0x647a:return self.l['TIMER_ISR'][1]
        if a==0x6474:return 0
        return super().read(a)
    def write(self,a,v):
        if a==25760:
            assert self.pc<24576 and 0<=v<4
            self.switches.append((self.pc,v))
            if self.bad_restore and self.pc==self.l.get('CURSOR_OVERLAY_RETURN_WRITE',[None,-1])[1]:return
            if self.bad_enter and self.pc!=self.l.get('CURSOR_OVERLAY_RETURN_WRITE',[None,-1])[1]:return
            self.sel=v;return
        if a in (3600,3601,3602,9998):return Hack.write(self,a,v)
        return super().write(a,v)
    def execute(self,ret):
        self.ram[14087]=self.l[ret][1];self.pc=self.l['GFX_CURSOR_INIT'][1]
        for n in range(16000):
            if self.pc in (self.l.get('CURSOR_OVERLAY_TRAP',[None,-1])[1],self.l.get('FAIL',[None,-1])[1]):
                return -1
            self.step(self.rom[self.pc+(8192*self.sel if self.pc>=24576 else 0)])
            if self.pc==self.l[ret][1]:return n+1
        raise AssertionError(('timeout',self.pc,self.sel))
    def outcome(self):
        return self.bank,self.ram[14088:14093],self.mem,self.writes,self.commits,self.live,self.d

def main(font):
    from atlas_cursor_overlay import build,components
    src=profile_source(font,True)
    prior,_,pl,pr,_=baseline(src);assert sha(prior)=='8119c9d47e278d946a2830e211193c55fd813ddc36abbc83f902508b27c8c7b8'
    new,_,nl,nr,_=build(src)
    assert nr['common_linked_words']<=pr["common_linked_words"]-450
    assert nl['GFX_CURSOR_INIT_PAGE'][0]==2 and nl['GFX_CURSOR_UPDATE'][0] is None
    for changed,reason in (
        (src+'\n@3600\nM=0\n@FAIL\n0;JMP\n','scratch collision'),
        (src+'\n@GFX_CURSOR_TILE\n0;JMP\n','external interior reference'),
        (src.replace('@14087\nM=D\n@GFX_CURSOR_INIT\n0;JMP','@14087\nM=D\nD=0\n@GFX_CURSOR_INIT\n0;JMP',1),'fixed call site drift'),
        (src.replace('(GFX_CURSOR_TILE)\n','(GFX_CURSOR_TILE)\n@SHELL_HELP\nD=A\n',1),'unexpected cursor relocation dependency'),
    ):
        assert changed!=src
        try:components(changed)
        except ValueError as e:assert reason in str(e),(reason,e)
        else:raise AssertionError('unsafe relocation accepted: '+reason)
    print('PASS four static relocation rejection probes')
    tests=0
    for sel in range(4):
        for cap,fail in [(0xc016,-1),(0,-1),(0xc015,-1)]+[(0xc016,i) for i in range(128)]:
            for ret in ('DESKTOP_CURSOR_ENTRY_READY','APP_CURSOR_READY'):
                a=Machine(prior,pl,sel,cap,fail);b=Machine(new,nl,sel,cap,fail)
                x=a.execute(ret);y=b.execute(ret)
                assert x>0 and y>0 and a.outcome()==b.outcome(),(cap,fail,sel,ret)
                assert b.sel==sel and b.ram[3600:3603]==[0]*3
                assert len(b.switches)==(2 if cap==0xc016 else 0)
                if cap==0xc016 and fail<0:
                    assert [b.mem[i] for i in range(128)]==cursor_words()
                    assert len(b.writes)==128 and b.ram[14088]==1
                elif cap==0xc016:assert len(b.writes)==fail+1 and not b.ram[14088]
                else:assert not b.writes and not b.ram[14088]
                if (cap,fail,sel,ret)==(0xc016,-1,0,'DESKTOP_CURSOR_ENTRY_READY'):
                    print('Native complete cursor init retires old/new',x,y,'selector writes',len(b.switches))
                tests+=1
    for fault in ('irq','busy','enter','restore','return'):
        m=Machine(new,nl,1,0xc016,-1)
        if fault=='irq':m.irq=1;m.irq_mask=1
        if fault=='busy':m.ram[3601]=1
        if fault=='enter':m.bad_enter=True
        if fault=='restore':m.bad_restore=True
        r=m.execute('KEY_POLL' if fault=='return' else 'APP_CURSOR_READY')
        assert r==-1,fault
        if fault!='restore':assert not m.writes,fault
    print('PASS cursor relocation',tests,'equivalent success/failure paths and five fail-stop probes',pr,nr,sha(new))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);main(p.parse_args().font)

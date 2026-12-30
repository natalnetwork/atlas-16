"""Current SDK32/0.39 + DOS candidate instruction fetch and real GUI renderer."""
import argparse,struct
from pathlib import Path
from atlas_app import AppMachine,GUI
from test_atlas_basic_app import COUNTER,compile_app
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from test_atlas_gui_reuse_candidate import Probe
from test_atx3_gui_render import raster
from test_atx3_banked import frame_ddr
from test_atlas_graphics_execute import A,B,SPAN
from package_atlas_dir_glob import profile_source

class Banked(Probe):
    def __init__(self,image,labels):
        super().__init__();self.rom=struct.unpack(f'<{len(image)//2}H',image)
        self.l=labels;self.sel=0;self.switches=[];self.irq=0;self.mask=4
        self.vector=labels['TIMER_ISR'][1];self.fail_restore=False
        self.compare_start=labels.get('ATX3_FRAME_COMPARE',[0,0])[1]
        self.compare_end=labels.get('GFX_REUSE_BEGIN',[0,0])[1]
    def read(self,a):
        if a==25760:return self.sel
        if a==0x6470:return self.irq
        if a==0x6471:return self.mask
        if a==0x647a:return self.vector
        return super().read(a)
    def write(self,a,v):
        if a==25760:
            assert self.pc<24576 and 0<=v<4
            self.switches.append((self.pc,v))
            if not (self.fail_restore and self.pc==self.l.get('GFX_REUSE_RETURN_WRITE',[0,-1])[1]):self.sel=v
            return
        super().write(a,v)
    def run(self,label,stop=None):
        self.pc=self.l[label][1];n=0
        while True:
            if self.pc==self.l.get('GFX_REUSE_ROM_TRAP',[None,-1])[1]:return -1
            assert self.pc!=self.l['FAIL'][1],label
            self.step(self.rom[self.pc+(8192*self.sel if self.pc>=24576 else 0)])
            n+=1
            if self.pc in [self.l[x][1] for x in ((stop,) if stop else ('KEY_POLL','CONSOLE_STEP','SHELL_START_OUTPUT'))]:return n
            assert n<10_000_000,(label,self.pc,self.sel)
    def command(self,name,kind,raw):
        self.ram[155]=1;self.ram[157]=len(name);self.ram[158]=0
        self.ram[160:160+len(name)]=list(map(ord,name));self.ram[43]=0;self.ram[44]=8;self.ram[189]=1
        self.run('SHELL_DISPATCH');assert self.ram[155]==5 and self.ram[43]==3 and self.ram[9664]==kind
        self.ram[43]=0;self.ram[44]=12;self.ram[155]=6;self.ram[131]=len(raw)
        self.ram[4096:6144]=struct.unpack('<2048H',raw.ljust(4096,b'\0'))
        self.run('SHELL_TYPE_READ')
    def poll(self):return self.run('SHELL_STEP')
    def key(self,code):self.ram[24]+=1;self.ram[25]=code;return self.poll()

def run(font_path,*,cursor_overlay=False,writer_reuse=False):
    src=profile_source(font_path,True)
    font=import_font(font_path,size=14,codepoints=range(32,127));rawfont=encode_font(font)
    from atlas_gui_reuse_banked import build
    if cursor_overlay:
        from atlas_cursor_overlay import build
    if writer_reuse:
        from atlas_writer_reuse import build
    img,_,labels,report,_=build(src)
    m=Banked(img,labels)
    m.command('FONT ATLAS.FNT',2,rawfont)
    raw=compile_app(COUNTER);app=AppMachine(raw,GUI)
    m.command('RUNGUI COUNTER.ATX',3,raw)
    m.poll()
    def pixels():
        assert m.ram[155]==14 and m.mode and m.front in (0,1)
        assert frame_ddr(m,m.ram[2806])==app.frame
        base=A if m.front==0 else B;p=raster(app.frame,font)
        assert [m.writes[base+i] for i in range(SPAN)]==[(p[i]<<8)|p[i+1] for i in range(0,len(p),2)]
    pixels()
    old=(m.front,m.starts,m.events,m.writes.copy())
    m.key(88);app.key(88);n=m.poll();pixels()
    assert old==(m.front,m.starts,m.events,m.writes), 'identical frame must retain acknowledged front'
    assert m.ram[3590]==1 and m.compare_reads>0
    # Full redraw when receipt lost, renderer context changes or VGA
    # goes unclean during protected reads. Check the whole pixel result.
    for fault in ('expired','font','vga','changed'):
        m.key(43 if fault=='changed' else 88);app.key(43 if fault=='changed' else 88)
        if fault=='expired':m.ram[3590]=0
        if fault=='font':m.ram[3593]^=1
        if fault=='vga':m.change_during_compare=True
        b=m.front;s=m.starts;m.poll();pixels();assert m.front!=b and m.starts>s
    # One common gate for all fixed continuations; actual four-page
    # execution restores 0..3 on return, including timer-only context.
    for sel in range(4):
        for kind in ('ARM','BEGIN','TRY'):
            m.sel=sel;m.irq=1;m.mask=4;m.vector=labels['TIMER_ISR'][1]
            assert m.run('GFX_REUSE_CALL_'+kind,'REUSE_AFTER_'+kind)>0
            assert m.sel==sel and m.ram[3597:3600]==[0,0,0]
    # Unsafe IRQ configuration bypasses without any overlay writes.
    m.irq=1;m.mask=1;m.ram[3590]=1
    sw=len(m.switches);m.run('GFX_REUSE_CALL_BEGIN','REUSE_AFTER_BEGIN')
    assert len(m.switches)==sw and m.ram[3589:3591]==[0,0]
    # Corrupt saved selector/restore readback cannot resume a guest.
    m.irq=0;m.sel=2;m.fail_restore=True;m.ram[3590]=1
    assert m.run('GFX_REUSE_CALL_ARM','REUSE_AFTER_ARM')==-1
    assert m.sel==3 and m.ram[3590]==0 and m.ram[3589]==0
    print('PASS banked generic native no-op',n,'; four forced redraws, 12 exact selector restores, IRQ bypass, fail-stop;',report)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--font',type=Path,required=True);p.add_argument("--cursor-overlay",action="store_true");p.add_argument("--writer-reuse",action="store_true");a=p.parse_args();run(a.font,cursor_overlay=a.cursor_overlay,writer_reuse=a.writer_reuse)

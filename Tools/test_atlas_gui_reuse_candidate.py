"""Actual linked unpatched GUI shell, real native app events and renderer."""
import argparse,tempfile,struct
from pathlib import Path
from atlas_app import AppMachine,GUI,TEXT
from test_atlas_basic_app import COUNTER,compile_app
from atlas_edit_app import editor_image
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from test_atx3_gui_shell import Combined
from test_atx3_gui_render import raster
from test_atx3_banked import frame_ddr
from test_atlas_graphics_execute import A,B,SPAN
from atlas_gui_reuse_candidate import build_candidate,linked_source

class Probe(Combined):
    def __init__(self):
        super().__init__();self.compare_reads=0;self.compare_start=0;self.compare_end=0;self.change_during_compare=False;self.fake_vga_error=False
    def read(self,a):
        if self.compare_start<=self.pc<self.compare_end and 28672<=a<32768:
            assert self.bank in (0x40d2,0x40d3)
            assert a<28672+3764;self.compare_reads+=1
            if self.change_during_compare:
                self.change_during_compare=False;self.fake_vga_error=True
        if a==0x6007 and self.fake_vga_error:
            self.fake_vga_error=False;return 2
        return super().read(a)
    def write(self,a,v):
        if self.compare_start<=self.pc<self.compare_end:
            assert a<16384 or a==25648,(self.pc,a,v)
        return super().write(a,v)

def run(font_path):
    font=import_font(font_path,size=14,codepoints=range(32,127));rawfont=encode_font(font)
    with tempfile.TemporaryDirectory() as td:
        rom,l=build_candidate(Path(td),font_path)
        original=(Path(td)/'atlas_boot.asm').read_text()
        for conflicting in ('(DOCUMENT_LEX)', '(WRITER_STRIDE_READY)', '@3510\nM=0'):
            try:linked_source(original+'\n'+conflicting+'\n')
            except ValueError as e:assert 'unsupported' in str(e) or 'collision' in str(e)
            else:raise AssertionError('accepted conflicting profile')
        m=Probe();m.compare_start=l['ATX3_FRAME_COMPARE'];m.compare_end=l['GFX_REUSE_BEGIN']
        m.initial=m.bank
        m.ram[3510]=0xdead # cold/app-load invalidation required
        cases=cycles=0
        def step(label):
            nonlocal cycles
            m.pc=l[label]
            for i in range(10_000_000):
                m.step(rom[m.pc])
                if m.pc in (l['KEY_POLL'],l['CONSOLE_STEP'],l['SHELL_START_OUTPUT']):
                    cycles+=i+1;return i+1
            raise AssertionError((label,m.pc))
        def command(name,kind,raw):
            m.ram[155]=1;m.ram[157]=len(name);m.ram[158]=0
            m.ram[160:160+len(name)]=list(map(ord,name));m.ram[43]=0;m.ram[44]=8;m.ram[189]=1
            step('SHELL_DISPATCH');assert m.ram[155]==5 and m.ram[43]==3 and m.ram[9664]==kind
            m.ram[43]=0;m.ram[44]=12;m.ram[155]=6;m.ram[131]=len(raw)
            m.ram[4096:6144]=struct.unpack('<2048H',raw.ljust(4096,b'\0'))
            step('SHELL_TYPE_READ')
        def poll():return step('SHELL_STEP')
        def key(code):m.ram[24]+=1;m.ram[25]=code;return poll()
        def check(app):
            nonlocal cases
            assert m.ram[155]==14 and m.mode and m.front in (0,1)
            assert frame_ddr(m,m.ram[2806])==app.frame
            base=A if m.front==0 else B;pixels=raster(app.frame,font)
            assert [m.writes[base+i] for i in range(SPAN)]==[(pixels[i]<<8)|pixels[i+1] for i in range(0,len(pixels),2)]
            assert m.bank==m.initial and m.ram[13744]==0 and m.ram[13747]==0
            assert m.ram[3510]==1 and m.ram[3511]==m.ram[2806] and m.ram[3512]==m.front
            cases+=1
        def snapshot():return m.front,m.starts,m.events,len(m.mode_requests),m.writes.copy(),m.compare_reads
        def noop(app,val,portable=None):
            before=snapshot();oldbank=m.ram[2806];e=key(val);app.key(val if portable is None else portable)
            assert m.ram[155]==13 and m.ram[3510]==2 and m.ram[2806]!=oldbank
            n=poll();check(app)
            after=snapshot();assert before[:5]==after[:5] and after[5]>before[5],(before[:4],after[:4])
            return e,n
        def change(app,val):
            before=snapshot();key(val);app.key(val);poll();check(app)
            assert m.front!=before[0] and m.starts>before[1] and m.events>before[2]
        command('FONT ATLAS.FNT',2,rawfont);assert m.ram[188]==70 and m.ram[3510]==0
        app=AppMachine(compile_app(COUNTER),GUI)
        command('RUNGUI COUNTER.ATX',3,compile_app(COUNTER));assert m.ram[155]==13 and m.ram[3510]==0
        full=poll();check(app)
        n1=noop(app,88);noop(app,89);noop(app,88)
        change(app,43);noop(app,88)
        # An expired receipt must never skip, even when descriptors match.
        key(88);app.key(88);m.ram[3510]=0;before=snapshot();forced_counter=poll();check(app)
        assert m.front!=before[0] and m.starts>before[1] and m.compare_reads==before[5]
        # A context mismatch after event causes the full redraw (no compare).
        key(88);app.key(88);m.ram[3513]^=1;before=snapshot();poll();check(app)
        assert m.front!=before[0] and m.starts>before[1] and m.compare_reads==before[5]
        # Async hardware error appearing during the comparison forces
        # full draw rather than using stale preflight.
        key(88);app.key(88);m.change_during_compare=True;before=snapshot();poll();check(app)
        assert m.front!=before[0] and m.starts>before[1] and m.compare_reads>before[5]
        # Actual mode transition must revoke receipt and not skip on return.
        key(141);app.switch(TEXT);assert m.ram[3510]==0
        poll();poll();m.text_ready=True;poll();assert m.ram[155]==14 and not m.mode and m.ram[3510]==0
        key(141);app.switch(GUI);assert m.ram[3510]==0
        before=snapshot();poll();check(app);assert m.starts>before[1] and m.compare_reads==before[5]
        noop(app,88)
        # Close/reload, then use real unpatched editor.
        key(140);poll();assert m.ram[3510]==0 and m.ram[2785]==0
        app=AppMachine(editor_image(),GUI);command('RUNGUI EDIT.ATX',3,editor_image());poll();check(app)
        # Same logical no-op event with/without receipt for comparison.
        key(130);app.key(256);m.ram[3510]=0;before=snapshot();forced_editor=poll();check(app)
        assert m.front!=before[0] and m.compare_reads==before[5]
        n2=noop(app,130,256) # HPS left mapped native 256, start no-op
        def ptr(x,y,btn,seq):
            m.sample=(x,y,0x8000|btn,0xc000|seq);return poll()
        # Real Home button ACTION with coherent pointer release. No-op
        # frame still resets click state and remains safe for next input.
        before=snapshot();ptr(20,40,1,1);ptr(20,40,0,2)
        ptr(20,40,1,3);ptr(20,40,0,4)
        assert m.ram[155]==13 and m.ram[2801]==2 and m.ram[2803]==1
        assert m.ram[3510]==2
        app.action(1);poll();check(app);after=snapshot()
        assert before[:5]==after[:5] and after[5]>before[5]
        assert m.ram[14071]==0
        change(app,65);noop(app,132,257) # right at end
        # Inject selector readback failure after successful event commit;
        # restored failure exits app instead of presenting either surface.
        key(132);app.key(257);m.select_fail=0x40d2;before=snapshot();poll()
        assert m.ram[3510]==0 and m.front==before[0] and m.starts==before[1] and m.events==before[2]
        assert m.ram[155] in (16,1) and m.bank==m.initial
        if m.ram[155]==16:poll()
        assert m.ram[2785]==0
        # Reopen and lose selector restore: deterministic quarantine.
        app=AppMachine(compile_app(COUNTER),GUI)
        command('RUNGUI COUNTER.ATX',3,compile_app(COUNTER));poll();check(app)
        key(88);app.key(88);m.select_fail=m.initial;before=snapshot();poll()
        assert m.ram[155]==15 and m.ram[3510]==0 and m.front==before[0] and m.starts==before[1] and m.events==before[2]
        print(f'PASS linked native reuse {cases} displayed frames, {cycles} Hack instructions, {len(rom)} words; initial Counter poll={full}, forced no-op Counter/Editor polls={forced_counter}/{forced_editor}, reused event/poll={n1}, Editor={n2}; compare reads={m.compare_reads}')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--font',type=Path,required=True);a=p.parse_args();run(a.font)

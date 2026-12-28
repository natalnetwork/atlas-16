"""Full opt-in ROM native GUI lifecycle: FONT/RUNGUI, pointer actions,
F1 dual-mode state preservation, ESC transcript restore.
Actual linked Hack instructions over guarded independent MMIO models.
"""
from pathlib import Path
import tempfile,struct,argparse,hashlib
from atlas_app import AppMachine,TEXT,GUI,Frame,Label,Button,TextView
from atlas_edit_app import editor_image
from test_atlas_basic_app import COUNTER,compile_app
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from test_atx3_gui_render import GUIModel,raster,pack
from test_atx3_text_render import expected
from test_atx3_banked import FRAME_BANKS,STATE_BANKS,frame_ddr
from test_atlas_graphics_execute import A,B,SPAN
from atlas_desktop_cursor_asm import cursor_words
from build_atlas_os_boot import build_boot
from hackasm import first_pass

class Combined(GUIModel):
    def __init__(self):
        super().__init__()
        self.banks={**self.frames,**{b:[0xdead]*4096 for b in (*STATE_BANKS,212)}}
        self.ram[2805]=0;self.ram[2806]=0;self.ram[2785]=0
        self.ram[155]=1;self.ram[20]=2;self.ram[142]=2;self.ram[147]=2
        self.ram[189]=1;self.ram[44]=8;self.ram[13747]=0;self.ram[13722]=2
        self.ram[13604:13608]=[14,12,10000+12*106+14,0x1e00]
        self.ram[10000:13604]=[0x1e00+(i%95+32) for i in range(3604)]
        self.shell_shadow=self.ram[10000:13604];self.ram[13619]=1
        self.text_ready=True;self.staging=False;self.stage=[];self.text_front=[0x1234]*3604
        self.sample=(0,0,0,0);self.tile={};self.regs=[0]*6;self.live=[0]*6
        self.text_commits=0;self.mode_requests=[]
    def read(self,a):
        a&=32767
        if a==0x6107:return 0xc016
        if 0x6440<=a<=0x6443:return self.sample[a-0x6440]
        if 28672<=a<=32767:
            b=self.bank&0x3fff
            if b==192:return self.tile.get(a-28672,0xffff)
            if b in self.banks:
                if b in (208+self.ram[2806],210+self.ram[2806]):assert self.bank&0x4000
                return self.banks[b][a-28672]
        if a==24705:return 2 if self.staging else int(self.text_ready)
        if a==24707:return len(self.stage)
        return super().read(a)
    def write(self,a,v):
        a&=32767;v&=65535
        if 0x6100<=a<=0x6105:self.regs[a-0x6100]=v;return
        if a==0x6106:assert v==0xc016;self.live=self.regs[:];return
        if 28672<=a<=32767:
            b=self.bank&0x3fff
            if b==192:assert a<28800 and not self.live[4];self.tile[a-28672]=v;return
            if b in self.banks:
                assert not self.bank&0x4000 and b in (209-self.ram[2806],211-self.ram[2806],212),(b,self.ram[2806])
                assert b!=212 or a<28672+3604
                self.banks[b][a-28672]=v;return
        if a==24704:
            if v==1:assert self.text_ready;self.stage=[];self.staging=True
            elif v==2:assert self.staging and len(self.stage)==3604;self.text_front=self.stage[:];self.staging=False;self.text_commits+=1;self.text_ready=False
            elif v==3:self.staging=False
            else:raise AssertionError(v)
            return
        if a==24706:assert self.staging;self.stage.append(v);return
        if a==24708:
            self.mode_requests.append(v)
            if v==0:self.mode=False;return
        super().write(a,v)

def main():
    p=argparse.ArgumentParser();p.add_argument("--font",required=True,type=Path);args=p.parse_args()
    f=import_font(args.font,size=14,codepoints=range(32,127));font=encode_font(f)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);build_boot(d,desktop_font=args.font,desktop_pointer=True,desktop_cursor=True,
            desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,sound_test=True,monitor_import=True,app_gui=True)
        rom=[int(w,16) for w in (d/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((d/"atlas_boot.asm").read_text().splitlines())
        assert len(rom)<32768
        m=Combined();cycles=cases=0
        def step(start):
            nonlocal cycles
            m.pc=labels[start]
            for i in range(10_000_000):
                m.step(rom[m.pc])
                if m.pc in (labels["KEY_POLL"],labels["CONSOLE_STEP"],labels["SHELL_START_OUTPUT"]):
                    cycles+=i+1;return
            raise AssertionError((start,m.pc))
        def command(name,kind,raw):
            m.ram[155]=1;m.ram[157]=len(name);m.ram[158]=0
            m.ram[160:160+len(name)]=list(map(ord,name));m.ram[43]=0;m.ram[44]=8;m.ram[189]=1
            step("SHELL_DISPATCH")
            assert m.ram[155]==5 and m.ram[43]==3 and m.ram[9664]==kind,(name,m.ram[155],m.ram[43],m.ram[9664],m.ram[188])
            m.ram[43]=0;m.ram[44]=12;m.ram[155]=6;m.ram[131]=len(raw)
            m.ram[4096:6144]=struct.unpack("<2048H",raw.ljust(4096,b"\0"))
            step("SHELL_TYPE_READ")
        def poll():step("SHELL_STEP")
        def key(code):m.ram[24]+=1;m.ram[25]=code;poll()
        def ptr(x,y,btn,seq):m.sample=(x,y,0x8000|btn,0xc000|seq);poll()
        def active_frame(a):
            b=m.ram[2806]
            assert m.ram[2805]==a.frame.mode and frame_ddr(m,b)==a.frame
        def check_gui(a):
            nonlocal cases
            active_frame(a);assert m.ram[155]==14 and m.mode and m.front in (0,1)
            base=A if m.front==0 else B;pixels=raster(a.frame,f)
            assert [m.writes[base+i] for i in range(SPAN)]==[(pixels[i]<<8)|pixels[i+1] for i in range(0,len(pixels),2)]
            assert m.bank==m.initial and m.ram[13744]==0 and m.ram[13747]==0
            cases+=1
        # GUI launch without a resource is rejected before touching app banks.
        command("RUNGUI COUNTER.ATX",3,compile_app(COUNTER));assert m.ram[188]==72 and not m.mode
        command("FONT ATLAS.FNT",2,font);assert m.ram[188]==70 and m.ram[3000]==1
        old_font=m.fonts.copy();old_sel=m.ram[3001]
        command("FONT BROKEN.FNT",2,font[:-1]);assert m.ram[188]==71 and m.ram[3001]==old_sel and m.fonts==old_font;cases+=3
        app=AppMachine(compile_app(COUNTER),GUI)
        command("RUNGUI COUNTER.ATX",3,compile_app(COUNTER));assert m.ram[155]==13
        poll();check_gui(app);assert m.ram[14088]==1 and [m.tile[i] for i in range(128)]==cursor_words()
        assert m.banks[212][:3604]==m.shell_shadow
        # Actual coherent pointer: held connect, release, drag cancel, click.
        ptr(20,40,1,1);ptr(20,40,0,2);assert m.ram[155]==14 and m.ram[14071]==0
        ptr(20,40,1,3);ptr(110,40,1,4);ptr(20,40,0,5);assert m.ram[155]==14
        ptr(20,40,1,6);ptr(20,40,0,7);assert m.ram[155]==13 and m.ram[2803]==1
        app.action(1);poll();check_gui(app)
        # Re-arm after new GUI frame, then second button.
        ptr(110,40,0,8);ptr(110,40,1,9);ptr(110,40,0,10)
        assert m.ram[155]==13 and m.ram[2803]==2;app.action(2);poll();check_gui(app)
        # Dual-mode state and document survive native F1, not two app instances.
        key(141);app.switch(TEXT);assert m.ram[155]==13
        poll();assert m.ram[155]==16 and not m.mode and m.live[4]==0
        poll();assert m.ram[155]==13;m.text_ready=True;poll();active_frame(app)
        assert m.ram[155]==14 and m.text_front==expected(app.frame);cases+=1
        key(43);app.key(43);m.text_ready=True;poll();active_frame(app);assert m.text_front==expected(app.frame);cases+=1
        key(141);app.switch(GUI);poll();check_gui(app)
        key(140);assert m.ram[155]==16 and not m.mode;poll()
        assert m.ram[188]==69 and m.ram[10000:13604]==m.shell_shadow and m.ram[2785]==0 and m.live[4]==0;cases+=1
        # Real edit app, same shared GUI renderer and editor buffer.
        app=AppMachine(editor_image(),GUI);command("RUNGUI EDIT.ATX",3,editor_image());poll();check_gui(app)
        key(65);app.key(65);poll();check_gui(app)
        key(128);app.key(10);poll();check_gui(app)
        key(66);app.key(66);poll();check_gui(app)
        # Last matching button wins, view overlays button. Hit-only synthetic
        # copied frame to exercise geometry not present in the stock app.
        b=FRAME_BANKS[m.ram[2806]]
        m.banks[b][:]=pack(Frame(GUI,(),(Button(0,0,40,40,7,"A"),Button(10,10,40,40,9,"B")),(12,12,10,10),TextView("",0)))
        for x,y,want in ((1,1,7),(11,11,9),(12,12,0),(50,50,0),(49,49,9)):
            m.ram[14076:14078]=[x,y];m.ram[14081]=labels["KEY_POLL"];step("APP_GUI_HIT_TEST")
            assert m.ram[14079]==want and m.bank==m.initial;cases+=1
        print(f"PASS linked native GUI shell {cases} cases, {cycles} Hack instructions, {len(rom)} words, ROM SHA256 {hashlib.sha256((d/'atlas_boot.hex').read_bytes()).hexdigest()}")
if __name__=="__main__":main()

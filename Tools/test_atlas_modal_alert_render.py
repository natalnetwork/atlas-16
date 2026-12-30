"""Actual staged alert, native bank install and shared renderer vs pixel oracle."""
import argparse
import hashlib
import json
import PIL
from PIL import features
from pathlib import Path
from PIL import Image
from atlas_atx3_banked import first_pass,second_pass
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from test_atx3_gui_font import load,run
from test_atx3_gui_render import GUIModel,pack,raster,draw,W,H,PAPER
from test_atlas_graphics_execute import A,B,SPAN
from test_atlas_modal_alert import ROOT,SOURCE,BASE,CAP,request,frame_for,OK_ACTION,CANCEL_ACTION
from test_atx3_banked import BankNative,assembled as bank_assembled
from test_atlas_basic_app import COUNTER,compile_app
from atlas_app import AppMachine,GUI,START
from atlas_modal_alert_renderer import source as renderer_source

INSTALL=ROOT/'Software/os/atlas_modal_alert_install_candidate.asm'
class Native(GUIModel):
    def __init__(self):
        super().__init__();self.installing=False;self.install_reads=[];self.install_writes=[];self.selects=0;self.select_fail=None;self.corrupt_offset=None
        self.ram[122:126]=[0]*4;self.mouse=(0,0,0,0)
    def read(self,a):
        a&=32767
        if 0x6440<=a<=0x6443:return self.mouse[a-0x6440]
        if self.installing and 28672<=a<=32767 and self.bank&0x3fff in (210,211):
            b=self.bank&0x3fff;assert b==211-self.ram[2806] and self.bank&0x4000
            assert a-28672<364
            self.install_reads.append((b,a-28672));return self.frames[b][a-28672]
        return super().read(a)
    def write(self,a,v):
        a&=32767;v&=65535
        if self.installing and a==25648:
            self.selects+=1
            if self.selects==self.select_fail:return
        if self.installing and 28672<=a<=32767 and self.bank&0x3fff in (210,211):
            b=self.bank&0x3fff;assert b==211-self.ram[2806] and not self.bank&0x4000
            o=a-28672;assert o<364
            self.install_writes.append((b,o));self.frames[b][o]=v^(1 if o==self.corrupt_offset else 0);return
        super().write(a,v)

def assembled(chrome=True,install_source=None,render_transform=renderer_source):
    fs=('atx3_gui_font.asm','atx3_gui_render.asm','graphics_native_glyph.asm','graphics_native_clip.asm','graphics_native_fill.asm','graphics_native_present.asm','desktop_mouse_sample.asm','desktop_pointer_state.asm')
    src=['(RETURN)','@RETURN','0;JMP']+SOURCE.read_text().splitlines()+(INSTALL.read_text() if install_source is None else install_source).splitlines()
    for name in fs:
        text=(ROOT/'Software/os'/name).read_text()
        if name=='atx3_gui_render.asm' and chrome:text=render_transform(text)
        src+=text.splitlines()
    # The existing pointer state machine ends at its dynamic hit entry. Bind
    # the exact existing app hit-test tail, not a second geometry engine.
    hit=(ROOT/'Software/os/shell_atx3_gui.asm').read_text();hit=hit[hit.index('(APP_GUI_HIT_TEST)'):];src+=['@APP_GUI_HIT_TEST','0;JMP']+hit.splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels

def stage(cpu,rom,labels,style,lines):
    cpu.ram[32:121]=request(1,style,lines=lines)
    n=run(cpu,rom,labels,'AES_ALERT_CALL',25000);assert cpu.ram[121]==1
    frame=frame_for(style,lines);expected=pack(frame);used=4+8*expected[0];payload=expected[1]
    assert cpu.ram[BASE:BASE+used]==expected[:used] and cpu.ram[BASE+260:BASE+260+payload]==expected[260:260+payload]
    return frame,expected,n

def install(cpu,rom,labels,expected,want=1,*,token=None,fail=None,corrupt=None,invalid_active=False):
    active=cpu.ram[2806];bank=cpu.bank;old={b:v[:] for b,v in cpu.frames.items()};oldstate=cpu.ram[122:126];oldstage=cpu.ram[BASE:BASE+CAP]
    cpu.ram[34]=cpu.ram[123] if token is None else token
    if invalid_active:cpu.ram[2806]=2
    cpu.installing=True;cpu.install_reads=[];cpu.install_writes=[];cpu.selects=0;cpu.select_fail=fail;cpu.corrupt_offset=corrupt
    n=run(cpu,rom,labels,'AES_ALERT_INSTALL',60000);cpu.installing=False
    assert cpu.ram[141]==want,(cpu.ram[141],want,fail,corrupt)
    assert cpu.ram[151:153]==([cpu.ram[123],211-active] if want==1 else [0,0])
    assert cpu.ram[122:126]==oldstate and cpu.ram[BASE:BASE+CAP]==oldstage and cpu.ram[2806]==(2 if invalid_active else active)
    assert cpu.frames[210+active]==old[210+active]
    if want!=4:assert cpu.bank==bank,(cpu.bank,bank,want)
    if want==1:
        target=211-active;offsets=list(range(4+8*expected[0]))+list(range(260,260+expected[1]));want_frame=old[target][:]
        for o in offsets:want_frame[o]=expected[o]
        assert cpu.frames[target]==want_frame
        assert cpu.install_writes==[(target,o) for o in offsets] and cpu.install_reads==[(target,o) for o in offsets]
    elif want==2:assert old==cpu.frames and not cpu.install_reads and not cpu.install_writes and cpu.selects==0
    return n,len(cpu.install_reads),len(cpu.install_writes)

def oracle(frame,font,chrome):
    plain=raster(frame,font)
    if not chrome:return plain
    # Native labels and buttons don't use the ordinary paper color as ink.
    # Independently compose the fixed panel behind those pixels.
    pixels=bytearray([0x16])*(W*H)
    def rect(x,y,w,h,color):
        for j in range(y,y+h):pixels[j*W+x:j*W+x+w]=bytes([color])*w
    rect(48,40,758,388,0x24);rect(50,42,754,384,PAPER);rect(50,42,754,52,0xb6)
    for i,p in enumerate(plain):
        if p!=PAPER:pixels[i]=p
    return bytes(pixels)

def render(cpu,rom,labels,frame,font,*,chrome=True,want=0,marker=None):
    # Trusted fixture binds the now-verified installed frame to the renderer
    # only for this invocation; then restores app selector. No production
    # app bank change, no display-presentation call or forged ACK.
    active=cpu.ram[2806];bank=cpu.bank;front=cpu.front;before=cpu.writes.copy();oldframes={b:v[:] for b,v in cpu.frames.items()};oldstate=cpu.ram[122:126]
    cpu.ram[2806]=1-active;cpu.ram[140]=int(chrome) if marker is None else marker;cpu.ram[3040]=labels['RETURN'];start=cpu.starts
    n=run(cpu,rom,labels,'ATX3_GUI_DRAW',12_000_000);cpu.ram[2806]=active
    assert cpu.frames==oldframes and cpu.ram[122:126]==oldstate and cpu.front==front and cpu.bank==bank
    assert cpu.ram[3041]==want,(cpu.ram[3041],want);assert cpu.ram[13744]==int(want==0)
    if want:
        if marker is not None:assert cpu.writes==before and cpu.starts==start
        return n,cpu.starts-start,None
    expected=oracle(frame,font,chrome);base=B if front==0 else A
    packed=[cpu.writes[base+i] for i in range(SPAN)];actual=bytes(v for w in packed for v in (w>>8,w&255))
    assert actual==expected,(hashlib.sha256(actual).hexdigest(),hashlib.sha256(expected).hexdigest())
    assert all(cpu.writes[k]==v for k,v in before.items() if not base<=k<base+SPAN)
    return n,cpu.starts-start,actual

def present(cpu,rom,labels):
    n=cpu.events;cpu.ram[13745]=labels['RETURN'];cycles=run(cpu,rom,labels,'GFX_NATIVE_PRESENT')
    assert cpu.ram[13746]==0 and cpu.ram[13744]==0 and cpu.events==n+1 and cpu.front==cpu.ram[13722]
    return cycles

def lifecycle(rom,labels,font,choice):
    m=Native();load(m,rom,labels,encode_font(font),1)
    code=compile_app(COUNTER);app=AppMachine(code,GUI);br,bl=bank_assembled();n=BankNative(br,bl,code);n.event(START,GUI,0,1,app)
    active=n.m.ram[2806];m.ram[2806]=active;m.ram[140]=0
    old=n.m.banks[210+active][:];draw(m,rom,labels,app.frame,font,native_frame=old);p=present(m,rom,labels)
    original=raster(app.frame,font);f,e,opn=stage(m,rom,labels,2,['Delete this file?','Cannot be undone.']);i,reads,writes=install(m,rom,labels,e)
    t,blits,pixels=render(m,rom,labels,f,font);assert pixels!=original
    def call(op, val=0,token=1,want=1):
        m.ram[32:121]=request(op,token=token,value=val)
        c=run(m,rom,labels,'AES_ALERT_CALL');assert m.ram[121]==want
        return c
    call(3,val=128,want=3) # ready back buffer is NOT visibility
    p+=present(m,rom,labels);call(2);assert m.ram[122]==2
    active_app=m.ram[2806];m.ram[2806]=1-active_app;m.ram[14070]=labels['RETURN'];m.ram[3102]=0
    run(m,rom,labels,'GFX_DESKTOP_INPUT_INIT');seq=0;events=[]
    def pointer(x,y,down,expected,*,gap=1):
        nonlocal seq
        seq=(seq+gap)&16383;m.mouse=(x,y,0x8000|down,0xc000|seq)
        run(m,rom,labels,'GFX_DESKTOP_INPUT_POLL');got=m.ram[14071]
        assert got==expected and m.ram[3102]==0,(x,y,down,got,expected);events.append(got)
    # A held button at connection, drag outside, and skipped sample never
    # create a confirmed action. Boundary x=404 is outside OK's half-open rect.
    pointer(200,340,1,0);pointer(200,340,0,0)
    pointer(200,340,1,0);pointer(404,340,1,0);pointer(200,340,0,0)
    pointer(200,340,1,0);pointer(200,340,0,0,gap=2)
    x=450 if choice==2 else 184;expected=CANCEL_ACTION if choice==2 else OK_ACTION
    pointer(x,320,1,0);pointer(x,320,0,expected)
    action=events[-1];m.ram[2806]=active_app;call(4,val=action);assert m.ram[122:125]==[3,1,choice]
    call(4,val=OK_ACTION,want=3)
    # Actual native restoration draws the old protected app frame, rather
    # than treating the alert close as authorization to return to the app.
    assert m.frames[210+active]==old
    m.ram[140]=0;m.ram[3040]=labels['RETURN'];run(m,rom,labels,'ATX3_GUI_DRAW',12_000_000);assert m.ram[3041]==0
    p+=present(m,rom,labels);base=A if m.front==0 else B
    actual=bytes(v for k in range(SPAN) for v in (m.writes[base+k]>>8,m.writes[base+k]&255))
    assert actual==original and m.frames[210+active]==old
    call(5);assert m.ram[122:126]==[0,1,0,0] and m.events==3
    print(f'PASS actual native app→alert→confirmed pointer {choice}→app restoration; 3 PRESENTs, exact old pixels, 9 pointer samples, {p} presentation guest retirements')

def main():
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--png',type=Path);a=p.parse_args()
    font=import_font(a.font,size=14,codepoints=range(32,127));rom,labels=assembled();m=Native();load(m,rom,labels,encode_font(font),1)
    total=0;rows=[]
    for active,style,lines in ((0,1,['File saved.']),(1,2,['Delete this file?','Cannot be undone.']),(0,2,['X'*20,'!'*20,'~'*20,'Z'*20])):
        m.ram[2806]=active;m.ram[122:126]=[0,0,0,0];m.ram[BASE:BASE+CAP]=[0xdead]*CAP
        f,e,n=stage(m,rom,labels,style,lines);i,r,w=install(m,rom,labels,e);assert r==w
        t,b,pixels=render(m,rom,labels,f,font);total+=n+i+t
        if style==2 and active==1 and a.png:
            rgb=bytes(c for v in pixels for c in (((v>>5)&7)*255//7,((v>>2)&7)*255//7,(v&3)*255//3))
            Image.frombytes('RGB',(W,H),rgb).save(a.png)
        # The same frame without private alert decoration is exact legacy renderer.
        t2,b2,_=render(m,rom,labels,f,font,chrome=False);assert b==b2+3;rows.append((n,i,t,b,r,t2,b2))
        install(m,rom,labels,e,want=2,token=0)
        install(m,rom,labels,e,want=2,invalid_active=True);m.ram[2806]=active
        render(m,rom,labels,f,font,want=2,marker=2)
        install(m,rom,labels,e,want=1)
        m.ram[122]=2;render(m,rom,labels,f,font,want=2,marker=1);m.ram[122]=1
        m.ram[151]+=1;render(m,rom,labels,f,font,want=2,marker=1);m.ram[151]-=1
        m.ram[152]^=1;render(m,rom,labels,f,font,want=2,marker=1);m.ram[152]^=1
    # Independent selector, readback and renderer fault cases.
    for fail,want in ((1,3),(2,3),(3,4)):
        m.bank=0x4567;install(m,rom,labels,e,want=want,fail=fail)
    m.bank=0x4567;install(m,rom,labels,e,want=3,corrupt=260);install(m,rom,labels,e,want=1)
    m.error_at=m.starts+2;render(m,rom,labels,f,font,want=2);assert m.ram[13744]==0
    print('PASS native installed modal frames and renderer pixel oracle:',rows,'total',total,'combined test ROM words',len(rom))
    ledger=json.loads((ROOT/'Spec/atlas_modal_alert_cycles_v1.json').read_text())['functional_native_renderer']
    if (font.source_sha256,PIL.__version__,features.version_module('freetype2'))==(ledger['font_sha256'],ledger['pillow'],ledger['freetype']):
        assert [list(row) for row in rows]==[w['counts'] for w in ledger['workloads']],'AES1a renderer budget changed; review and measure again'
        print('PASS pinned three-case functional renderer budget')
    else:print('Different font/rasterizer: exact pixel oracle passed; pinned cycle budget not compared')
    lifecycle(rom,labels,font,2);lifecycle(rom,labels,font,1)
if __name__=='__main__':main()

"""Actual native GUI drawing versus independent RGB332 raster oracle.

The renderer produces only a complete back surface; no host Canvas or
publication is substituted for trusted ROM drawing.
"""
import argparse,hashlib
from pathlib import Path
from atlas_app import AppMachine,GUI,START,KEY,ACTION,Frame,Label,Button,TextView
from atlas_edit_app import editor_image
from test_atlas_basic_app import COUNTER,compile_app
from test_atx3_banked import BankNative,FRAME_BANKS,assembled as bank_assembled
from test_atx3_gui_font import FontCPU,load,run
from atlas_atx3_gui_font import encode_font
from atlas_graphics_font import import_font
from atlas_atx3_banked import ROOT,first_pass,second_pass
from test_atlas_graphics_execute import A,B,SPAN

W,H=854,480
PAPER,EDGE,CHROME,HILITE,WHITE,INK,BLUE=0xdb,0x24,0xb6,0xff,0xff,0,0x16

def raster(frame,font,view_colors=None,view_pitch=16):
    pix=bytearray([PAPER])*(W*H);asc=font.ascent;lh=max(17,font.ascent+font.descent)
    def rect(x,y,w,h,c):
        assert 0<=x<x+w<=W and 0<=y<y+h<=H
        for row in range(y,y+h):pix[row*W+x:row*W+x+w]=bytes([c])*w
    def glyph(ch,pen,baseline,clip=None,color=INK):
        g=font.glyphs[ord(ch)];x=pen+g.left;y=baseline+g.top
        if clip is not None:
            a,b,c,d=clip
            if x<a or y<b or x+g.width>c or y+g.height>d:return g.advance
        for dy,mask in enumerate(g.rows[:g.height]):
            for dx in range(g.width):
                if mask>>dx&1 and 0<=x+dx<W and 0<=y+dy<H:pix[(y+dy)*W+x+dx]=color
        return g.advance
    def text(t,x,y,clip=None):
        for ch in t:
            if x>=W:break
            x+=glyph(ch,x,y,clip)
    for l in frame.labels:text(l.text,l.x,l.y+asc)
    for b in frame.buttons:
        x,y,w,h=b.x,b.y,b.w,b.h;rect(x,y,w,h,EDGE)
        if w>2 and h>2:
            rect(x+1,y+1,w-2,h-2,CHROME);rect(x+1,y+1,w-2,1,HILITE);rect(x+1,y+1,1,h-2,HILITE)
            tw=sum(font.glyphs[ord(c)].advance for c in b.text)
            text(b.text,x+max(1,(w-tw)//2),y+max(1,(h-lh)//2)+asc,(x+1,y+1,x+w-1,y+h-1))
    if frame.view is not None:
        x,y,w,h=frame.viewport;rect(x,y,w,h,EDGE)
        if w>2 and h>2:rect(x+1,y+1,w-2,h-2,WHITE)
        cols=(w-8)//view_pitch;rows=(h-8)//lh
        if cols>=1 and rows>=1:
            coords=[];r=c=0
            for ch in frame.view.text+" ":
                if c==cols:r+=1;c=0
                coords.append((r,c))
                if ch=="\n":r+=1;c=0
                else:c+=1
            cr,cc=coords[frame.view.caret];top=max(0,cr-rows+1)
            clip=(x+4,y+4,x+w-4,y+h-4)
            for i,((r,c),ch) in enumerate(zip(coords,frame.view.text)):
                if top<=r<top+rows and ch!="\n":glyph(ch,x+4+c*view_pitch,y+4+(r-top)*lh+asc,clip,INK if view_colors is None else view_colors[i])
            rect(x+4+cc*view_pitch,y+4+(cr-top)*lh,2,lh,BLUE)
    return bytes(pix)

def pack(f):
    b=[0xdead]*4096;payload=[];records=[]
    for o in f.labels:records.append((36,o.x,o.y,1,1,0,len(payload),len(o.text)));payload+=list(map(ord,o.text))
    for o in f.buttons:records.append((38,o.x,o.y,o.w,o.h,o.action,len(payload),len(o.text)));payload+=list(map(ord,o.text))
    if f.view is not None:
        x,y,w,h=f.viewport;t=f.view.text
        records.append((37,x,y,w,h,f.view.caret,len(payload),len(t)));payload+=list(map(ord,t))
    b[:4]=[len(records),len(payload),int(f.view is not None),f.mode]
    for i,r in enumerate(records):b[4+i*8:12+i*8]=r
    b[260:260+len(payload)]=payload
    return b

class GUIModel(FontCPU):
    def __init__(self):
        super().__init__();self.frames={b:[0xdead]*4096 for b in FRAME_BANKS};self.ram[2785]=1;self.ram[2805]=2;self.ram[2806]=0
        self.frame_reads=0;self.mode=False
    def read(self,a):
        a&=32767
        if 28672<=a<=32767 and self.bank&0x3fff in FRAME_BANKS:
            assert self.bank==(0x4000|FRAME_BANKS[self.ram[2806]])
            assert a-28672<3764;self.frame_reads+=1;return self.frames[self.bank&0x3fff][a-28672]
        return super().read(a)
    def write(self,a,v):
        a&=32767
        if 28672<=a<=32767:assert self.bank&0x3fff not in FRAME_BANKS
        super().write(a,v)

def assembled():
    src=["(RETURN)","@RETURN","0;JMP"]+sum([(ROOT/"Software/os"/x).read_text().splitlines() for x in ("atx3_gui_font.asm","atx3_gui_render.asm","graphics_native_glyph.asm","graphics_native_clip.asm","graphics_native_fill.asm")],[])
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels

def draw(m,r,l,frame,font,want=0,*,bad=None,native_frame=None):
    original=m.bank;old={k:v[:] for k,v in m.frames.items()};other=m.writes.copy();orig_front=m.front;events=m.events
    b=FRAME_BANKS[m.ram[2806]];m.frames[b]=pack(frame) if native_frame is None else native_frame[:]
    if bad:bad(m.frames[b])
    snapshot=m.frames[b][:]
    m.ram[3040]=l["RETURN"];c=run(m,r,l,"ATX3_GUI_DRAW",max_steps=12_000_000)
    assert m.ram[3041]==want,(m.ram[3041],want);assert m.frames[b]==snapshot and m.frames[FRAME_BANKS[1-m.ram[2806]]]==old[FRAME_BANKS[1-m.ram[2806]]]
    assert m.bank==original and m.front==orig_front and m.events==events
    assert m.ram[13744]==int(want==0)
    if want==0:
        p=raster(frame,font);base=B if m.front==0 else A
        assert all(m.writes[k]==v for k,v in other.items() if not base<=k<base+SPAN)
        assert [m.writes[base+i] for i in range(SPAN)]==[(p[i]<<8)|p[i+1] for i in range(0,len(p),2)],hashlib.sha256(p).hexdigest()
    else:
        if bad or want in (1,3):assert m.writes==other
    return c

def main():
    a=argparse.ArgumentParser();a.add_argument("--font",required=True,type=Path);args=a.parse_args()
    f=import_font(args.font,size=14,codepoints=range(32,127));rom,l=assembled();m=GUIModel()
    cycles=load(m,rom,l,encode_font(f),1);count=0
    # True app frame sequence with reference bytecode semantics.
    br,bl=bank_assembled()
    for raw,events in ((editor_image(),[(KEY,65),(KEY,10),(KEY,66),(ACTION,1)]),(compile_app(COUNTER),[(ACTION,1),(ACTION,2)])):
        app=AppMachine(raw,GUI);n=BankNative(br,bl,raw)
        for event in [(START,0)]+events:
            if event[0]==KEY:app.key(event[1])
            elif event[0]==ACTION:app.action(event[1])
            n.event(event[0],GUI,event[1],1,app)
            m.ram[2806]=n.m.ram[2806]
            cycles+=draw(m,rom,l,app.frame,f,native_frame=n.m.banks[FRAME_BANKS[m.ram[2806]]]);count+=1
            m.front=1 if m.front==0 else 0;m.ram[13722]=m.front;m.ram[2806]=1-m.ram[2806]
    # Tiny widgets, screen clipping, overlapping viewport, wrap/scroll/caret.
    frame=Frame(GUI,(Label(850,479,"Clip"),Label(0,0,"Stack")),(Button(1,1,1,1,1,"A"),Button(3,3,7,10,2,"W"),Button(100,10,40,30,3,"Wide text")),(10,10,45,43),TextView("A\nBCDEFGH\nXYZ",11))
    cycles+=draw(m,rom,l,frame,f);count+=1
    for off,value in [(0,33),(1,3505),(2,2),(3,1),(4,39),(5,854),(6,480),(7,0),(8,2),(9,1),(10,1),(11,81),(260,10),(260,65535),(20,38),(23,0),(25,0),(27,81),(33,1)]:
        def bad(b):b[off]=value
        if pack(frame)[off]==value:continue
        cycles+=draw(m,rom,l,frame,f,2,bad=bad);count+=1
    m.ram[3000]=0;cycles+=draw(m,rom,l,frame,f,3);count+=1;m.ram[3000]=1
    m.error_at=m.starts+1;cycles+=draw(m,rom,l,frame,f,2);count+=1
    print(f"PASS native GUI renderer {count} cases, {cycles} Hack instructions, {len(rom)} test ROM words")
if __name__=="__main__":main()

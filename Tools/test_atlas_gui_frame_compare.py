"""Compare exact used ATX3 descriptor bytes, not surface provenance."""
from pathlib import Path
import random, argparse
from atlas_atx3_banked import ROOT,first_pass,second_pass
from hack_ref import Hack
from test_atx3_gui_render import pack, raster, draw, assembled as renderer, GUIModel
from test_atx3_gui_font import load,run
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from atlas_app import Frame,Label,Button,TextView,GUI,START,KEY,ACTION
from atlas_edit_app import editor_image
from test_atlas_basic_app import COUNTER,compile_app
from test_atx3_banked import BankNative,assembled as bank_assembled
from atlas_app import AppMachine

W=28672; S=3500; B0=16594; B1=16595; SELECT=25648
CANDIDATE=ROOT/'Software/os/atx3_gui_frame_compare_candidate.asm'

def assembled():
    src=['(RETURN)','@RETURN','0;JMP']+CANDIDATE.read_text().splitlines()
    l=first_pass(src);sym=l.copy();r=[int(x,2) for x in second_pass(src,sym)];assert l==sym
    return r,l

def expected(a,b):
    if a[:4]!=b[:4]:return 0
    n,p,v,m=a[:4]
    if not (0<=n<=32 and 0<=p<=3504 and v in (0,1) and m==2):return 0
    return int(a[4:4+8*n]==b[4:4+8*n] and a[260:260+p]==b[260:260+p])

class CompareCPU(Hack):
    def __init__(self,a,b,initial,fail_at=0):
        super().__init__();self.ram[:]=[0xdead]*16384
        self.banks={B0:a[:],B1:b[:]};self.bank=initial;self.initial=initial
        self.reads=[];self.selects=0;self.fail_at=fail_at
    def read(self,a):
        a&=32767
        if a==SELECT:return self.bank
        if W<=a<W+4096:
            assert self.bank in self.banks and a-W<3764
            self.reads.append((self.bank,a-W));return self.banks[self.bank][a-W]
        assert S<=a<=S+11,(self.pc,a,'local read')
        return super().read(a)
    def write(self,a,v):
        a&=32767;v&=65535
        if a==SELECT:
            assert v in (B0,B1,self.initial)
            self.selects+=1
            if self.selects!=self.fail_at:self.bank=v
            return
        assert S+1<=a<=S+11,(self.pc,a,'local write')
        super().write(a,v)

def compare(r,l,a,b,initial=0x4567,fail_at=0,want=None):
    c=CompareCPU(a,b,initial,fail_at);c.ram[S]=l['RETURN'];before=c.ram[:]
    cycles=run(c,r,l,'ATX3_FRAME_COMPARE',max_steps=400000)
    if want is None:want=expected(a,b)
    assert c.ram[S+1]==want,(want,c.ram[S+1],fail_at,c.bank)
    assert c.bank==initial or want==3
    assert c.banks=={B0:a,B1:b}
    assert c.ram[:S+1]==before[:S+1] and c.ram[S+12:]==before[S+12:]
    # Actual accesses never enter unused descriptor or tail areas when header valid.
    if want==1:
        n,p,_,_=a[:4]
        offsets=list(range(4+8*n))+list(range(260,260+p))
        assert [o for bank,o in c.reads if bank==B0]==offsets
        # Candidate may re-read header fields from B1 for the bounds.
        assert [o for bank,o in c.reads if bank==B1][:4]==list(range(4))
        assert [o for bank,o in c.reads if bank==B1]==list(range(4))+[0,1,2,3,0]+list(range(4,4+8*n))+[1]+list(range(260,260+p))
    return cycles,len(c.reads),c.selects

def fixtures():
    rng=random.Random(0xA716)
    blank=pack(Frame(GUI,(),(),None,None))
    sample=pack(Frame(GUI,(Label(3,5,'Title'),),(Button(20,20,90,24,1,'OK'),),(20,70,185,90),TextView('ABC\nxyz',3)))
    yield blank,blank[:]
    yield sample,sample[:]
    # Changes to each used structural/character field (even if not visual).
    for off in list(range(4+8*sample[0]))+list(range(260,260+sample[1])):
        b=sample[:];b[off]^=1;yield sample,b
    for off in (4+8*sample[0],259,260+sample[1],3763,4095):
        b=sample[:];b[off]^=0xffff;yield sample,b
    # Equal but out-of-bounds headers are not accepted.
    for off,v in ((0,33),(0,65535),(1,3505),(1,32768),(2,2),(2,65535),(3,1),(3,65535)):
        a=sample[:];a[off]=v;yield a,a[:]
    # Stress maximal allowed raw bounds; equality is not structural validity.
    for n,p in ((32,3504),(0,0),(32,0),(0,3504),(1,1),(31,3503)):
        a=[rng.randrange(65536) for _ in range(4096)];a[:4]=[n,p,0,2];b=a[:]
        yield a,b
        if p:b[259+p]^=0x8000;yield a,b
        if n:b=a[:];b[3+8*n]^=0x8000;yield a,b
    for _ in range(40):
        n,p=rng.randrange(33),rng.randrange(3505)
        a=[rng.randrange(65536) for _ in range(4096)];a[:4]=[n,p,rng.randrange(2),2]
        b=a[:];b[rng.randrange(4096)]^=1;yield a,b

def main():
    p=argparse.ArgumentParser();p.add_argument('--font',type=Path,required=True);args=p.parse_args()
    r,l=assembled();count=cycles=reads=0
    for a,b in fixtures():
        c,d,_=compare(r,l,a,b);count+=1;cycles+=c;reads+=d
    sample=list(fixtures())[1][0]
    c,d,s=compare(r,l,sample,sample)
    for i in (1,2,3,4,s-2,s-1):
        compare(r,l,sample,sample,fail_at=i,want=2)
    compare(r,l,sample,sample,fail_at=s,want=3)
    compare(r,l,sample,sample,initial=B0)
    compare(r,l,sample,sample,initial=B1)
    print(f'PASS exact frame predicate {count+9} native cases, {cycles} instructions, {reads} protected reads, {len(r)-2} ROM words')
    font=import_font(args.font,size=14,codepoints=range(32,127));rr,rl=renderer();m=GUIModel();load(m,rr,rl,encode_font(font),1)
    br,bl=bank_assembled();measures=[]
    for name,raw,idle,evt in (('Editor',editor_image(),256,(KEY,65)),('Counter',compile_app(COUNTER),88,(ACTION,1))):
        n=BankNative(br,bl,raw);app=AppMachine(raw,GUI);n.event(START,GUI,0,1,app)
        frame=app.frame;bank=n.m.ram[2806];a=n.m.banks[210+bank][:]
        m.ram[2806]=bank;m.front=2;m.ram[13722]=2
        draw(m,rr,rl,frame,font,native_frame=a)
        # Actual successful no-op KEY event commits the other frame bank.
        app.key(idle);n.event(KEY,GUI,idle,1,app)
        nextbank=n.m.ram[2806];same=n.m.banks[210+nextbank][:]
        assert nextbank!=bank and raster(frame,font)==raster(app.frame,font)
        c,d,_=compare(r,l,a,same,want=1)
        m.ram[2806]=nextbank;m.front=0;m.ram[13722]=0
        before=m.starts;render_cycles=draw(m,rr,rl,app.frame,font,native_frame=same)
        blits=m.starts-before
        # Both published-surface candidates have exactly the same packed pixels.
        from test_atlas_graphics_execute import A,B,SPAN
        assert all(m.writes[A+i]==m.writes[B+i] for i in range(SPAN))
        # Real state update changes the frame; exact predicate cannot skip it.
        kind,val=evt
        if kind==KEY:app.key(val)
        else:app.action(val)
        n.event(kind,GUI,val,1,app);b=n.m.banks[210+n.m.ram[2806]][:]
        assert raster(frame,font)!=raster(app.frame,font)
        compare(r,l,same,b,want=0)
        m.front=1;m.ram[13722]=1;m.ram[2806]=n.m.ram[2806]
        draw(m,rr,rl,app.frame,font,native_frame=b)
        assert c<render_cycles
        measures.append((name,c,render_cycles,d,blits))
    # Explicit negative provenance demonstration: equal descriptors need
    # not produce equal pixels under a different raster/font identity.
    alt=import_font(args.font,size=13,codepoints=range(32,127))
    assert raster(frame,font)!=raster(frame,alt)
    compare(r,l,a,a,want=1)
    print('PASS native raster comparison benchmark (predicate only, not integrated skip):',measures)
if __name__=='__main__':main()

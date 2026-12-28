"""Actual Hack renderer against an independent text-cell oracle and guarded aperture."""
from pathlib import Path
from atlas_app import AppMachine,Frame,Label,TextView,TEXT,GUI,START,KEY
from atlas_edit_app import editor_image
from test_atlas_basic_app import compile_app,COUNTER
from atlas_atx3_banked import source,ROOT,first_pass,second_pass,FRAME_BANKS
from test_atx3_banked import BankCPU,BankNative,run
from hack_ref import Hack

R=2928
SHADOW=10000
BLANK=0x1e20
def expected(f):
    a=[BLANK]*3604
    for lab in f.labels:
        for i,c in enumerate(lab.text[:106-lab.x]):
            a[106*lab.y+lab.x+i]=0x1e00+ord(c)
    if f.view is not None:
        x,y,w,h=f.viewport
        for row in range(y,y+h): a[row*106+x:row*106+x+w]=[BLANK]*w
        positions=[];r=c=0
        for i,ch in enumerate(f.view.text+" "):
            if c==w:r+=1;c=0
            positions.append((r,c))
            if ch=="\n":r+=1;c=0
            else:c+=1
        cr,cc=positions[f.view.caret]; top=max(0,cr-h+1)
        for (r,c),ch in zip(positions,f.view.text):
            if top<=r<top+h and ch!="\n":
                a[(y+r-top)*106+x+c]=0x1e00+ord(ch)
        i=(y+cr-top)*106+x+cc
        a[i]=0xe100+(a[i]&255)
    return a

class RenderCPU(BankCPU):
    def begin_render(self):
        self.rendering=True;self.aperture=[];self.stage=[];self.front=[0x1234]*3604
        self.display=0x8000;self.ready=True;self.staging=False;self.reject_count=False;self.restore_fault=False
        self.selects=[];self.select_fault=False
    def read(self,a):
        if not getattr(self,"rendering",False):return super().read(a)
        a &= 32767
        if a==0x6430:return self.bank
        if 28672<=a<28672+3764:
            assert self.bank==(0x4000|FRAME_BANKS[self.ram[2806]])
            return self.banks[self.bank&0x3fff][a-28672]
        if a==24709:return self.display
        if a==24705:return 2 if self.staging else int(self.ready)
        if a==24707:return len(self.stage)-int(self.reject_count)
        assert a in (20,2785,2805,2806) or R<=a<R+70 or SHADOW<=a<13604 or 13609<=a<=13613,(self.pc,a,"read")
        return Hack.read(self,a)
    def write(self,a,v):
        if not getattr(self,"rendering",False):return super().write(a,v)
        a&=32767;v&=65535
        if a==0x6430:
            assert v in (self.initial,0x4000|FRAME_BANKS[self.ram[2806]])
            self.selects.append(v)
            if not ((v==self.initial and self.restore_fault) or (v!=self.initial and self.select_fault)):self.bank=v
            return
        if a==24704:
            assert self.bank==self.initial
            self.aperture.append(v)
            if v==1:assert self.ready;self.stage=[];self.staging=True
            elif v==2:assert self.staging and len(self.stage)==3604;self.front=self.stage[:];self.staging=False
            elif v==3:self.staging=False
            else:raise AssertionError(v)
            return
        if a==24706:
            assert self.staging and len(self.stage)<3604
            self.stage.append(v);return
        assert R+1<=a<R+70 or SHADOW<=a<13604 or 13609<=a<=13613,(self.pc,a,"write")
        Hack.write(self,a,v)

def assembled():
    src=["(RETURN)","@RETURN","0;JMP"]+source().splitlines()+(ROOT/"Software/os/text854.asm").read_text().splitlines()+(ROOT/"Software/os/atx3_text_render.asm").read_text().splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)]
    assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels

def render(m,rom,labels,want,f=None):
    before=m.front[:];banks={k:v[:] for k,v in m.banks.items()};shadow=m.ram[SHADOW:13604]
    m.ram[R]=labels["RETURN"];m.aperture=[]
    c=run(m,rom,labels,"ATX3_TEXT_RENDER",2000000)
    assert m.ram[R+1]==want,(m.ram[R+1],want)
    assert m.banks==banks
    if not m.restore_fault:assert m.bank==m.initial
    if want==0:
        assert m.aperture==[1,2]
        assert m.front==expected(f)
        assert m.ram[SHADOW:13604]==m.front
    else:
        assert m.front==before
        if m.reject_count:assert m.aperture==[1,3]
        if not m.reject_count and not m.restore_fault:assert m.aperture==[] and m.ram[SHADOW:13604]==shadow
    return c

def native():
    rom,labels=assembled();cycles=count=0
    for image,keys in ((editor_image(),[ord(c) for c in "abcdef\n01234"]+[256,256,261,8,10,90]),(compile_app(COUNTER),[ord(c) for c in "++-+"])):
        n=BankNative(rom,labels,image);a=AppMachine(image,TEXT)
        n.event(START,TEXT,0,1,a)
        m=n.m;m.__class__=RenderCPU;m.begin_render()
        cycles+=render(m,rom,labels,0,a.frame);count+=1
        for k in keys:
            m.rendering=False;a.key(k);n.event(KEY,TEXT,k,1,a)
            m.rendering=True;cycles+=render(m,rom,labels,0,a.frame);count+=1
    return rom,labels,m,count,cycles

def pack(f):
    data=[0]*4096;payload=[];records=[]
    for l in f.labels:records.append((36,l.x,l.y,1,1,0,len(payload),len(l.text)));payload+=list(map(ord,l.text))
    if f.view is not None:
        x,y,w,h=f.viewport;t=f.view.text;records.append((37,x,y,w,h,f.view.caret,len(payload),len(t)));payload+=list(map(ord,t))
    data[:4]=[len(records),len(payload),int(f.view is not None),f.mode]
    for i,r in enumerate(records):data[4+i*8:12+i*8]=r
    data[260:260+len(payload)]=payload
    return data

def main():
    rom,labels,m,count,cycles=native()
    cases=[Frame(TEXT,(Label(104,33,"ABCDE"),Label(0,0,"OVERLAP")),(),(0,0,4,2),TextView("1234\nABCDEFGH\nXYZ",i)) for i in range(18)]
    cases += [Frame(TEXT,(),(),(105,33,1,1),TextView("A\nB",i)) for i in range(4)]
    cases += [Frame(TEXT,(),(),(1,1,5,3),TextView("X"*1024,1024)),Frame(TEXT,(),(),None,None),Frame(TEXT,tuple(Label(i, i, "Z"*80) for i in range(31)),(),(0,0,106,34),TextView("A"*1024,1024))]
    for f in cases:
        m.banks[FRAME_BANKS[m.ram[2806]]]=pack(f);cycles+=render(m,rom,labels,0,f);count+=1
    f=cases[0];b=FRAME_BANKS[m.ram[2806]];valid=pack(f)
    for off,value in [(0,33),(0,65535),(1,3505),(2,2),(3,2),(4,38),(5,106),(6,34),(7,0),(8,2),(9,1),(10,1),(11,81),(260,10),(260,65535),(20,38),(21,65535),(23,107),(24,35),(25,1025),(26,3504),(27,1025),(260+valid[11]+valid[19],127)]:
        m.banks[b]=valid[:];m.banks[b][off]=value;cycles+=render(m,rom,labels,2);count+=1
    m.banks[b]=valid
    for status,want in [(0,3),(0x8001,1),(0x8002,2),(0x8004,3)]:
        m.display=status;cycles+=render(m,rom,labels,want);count+=1
    m.display=0x8000
    for addr,bad in ((20,1),(2785,2),(2805,2),(2806,2)):
        old=m.ram[addr];m.ram[addr]=bad;cycles+=render(m,rom,labels,3);count+=1;m.ram[addr]=old
    m.select_fault=True;cycles+=render(m,rom,labels,2);count+=1;m.select_fault=False
    m.ready=False;cycles+=render(m,rom,labels,1);count+=1;m.ready=True
    m.reject_count=True;cycles+=render(m,rom,labels,2);count+=1;m.reject_count=False
    m.restore_fault=True;cycles+=render(m,rom,labels,2);count+=1;m.restore_fault=False;m.bank=m.initial
    print(f"PASS native text renderer {count} cases, {cycles} Hack instructions, {len(rom)} combined test ROM words")
if __name__=="__main__":main()

"""Independent typed Window table model; compare actual native instructions."""
import argparse,json,random
from pathlib import Path
from atlas_atx3_banked import ROOT,first_pass,second_pass
from hack_ref import Hack
from test_atx3_gui_font import run

SOURCE=ROOT/'Software/os/atlas_aes_window_candidate.asm'
BASE=512;N=64;SENTINEL=0xdead
MAX=(0,26,854,428)

def request(op,owner=1,handle=0,flags=0,rect=(0,0,0,0),rev=0):
    return [op,owner,handle,flags,*rect,rev]

def geometry(r):
    x,y,w,h=r
    return 0<=x<854 and 26<=y<454 and 72<=w<=854 and 48<=h<=428 and x+w<=854 and y+h<=454

class Oracle:
    def __init__(self,last=0,active=0,records=None):
        self.last=last;self.active=active
        self.rows=[list(r) for r in records] if records is not None else [[0]*16 for _ in range(4)]
    def emit(self,status,row=None,event=0):
        return [status,row[1] if row else 0,event,*(row if row else [0]*16)]
    def call(self,req):
        op,owner,handle,flags,x,y,w,h,rev=req;r=[x,y,w,h]
        if op not in range(1,8) or not 1<=owner<=32767:return self.emit(2)
        if op==1:
            if handle or flags>3 or not geometry(r):return self.emit(2)
            free=next((i for i,t in enumerate(self.rows) if not t[0]),None)
            if free is None:return self.emit(7)
            if self.last>=32767:return self.emit(6)
            self.last+=1;t=[1,self.last,owner,flags,1,1,*r,*r,0,0];self.rows[free]=t
            return self.emit(1,t)
        if not 1<=handle<=32767:return self.emit(4)
        t=next((t for t in self.rows if t[0]==1 and t[1]==handle and t[2]==owner),None)
        if t is None:return self.emit(4)
        if op==3:return self.emit(1,t)
        if rev!=t[5]:return self.emit(4)
        if op==6:
            if self.active==handle:self.active=0
            t[:]=[0]*16
            return self.emit(1)
        if op==2:
            if t[4]!=1 or self.active:return self.emit(3)
            if t[5]==32767:return self.emit(6)
            self.active=handle;t[4]=2;t[5]+=1;return self.emit(1,t)
        if op==4:
            if flags>3:return self.emit(2)
            if t[4]==3 and not flags&2:return self.emit(3)
            if flags==t[3]:return self.emit(1,t)
            if t[5]==32767:return self.emit(6)
            t[3]=flags;t[5]+=1;return self.emit(1,t)
        if op==7:
            if t[4]==3:return self.emit(3)
            if not geometry(r):return self.emit(2)
            if t[5]==32767:return self.emit(6)
            t[6:10]=r;t[10:14]=r;t[5]+=1;return self.emit(1,t)
        assert op==5
        if t[4] not in (2,3) or self.active!=handle:return self.emit(3)
        xx,yy,ww,hh=t[6:10];right=xx+ww
        if not (xx<=x<right and yy<=y<yy+24):return self.emit(5)
        if t[3]&1 and x>=right-24:return self.emit(1,t,1)
        if t[3]&1:right-=24
        if not (t[3]&2 and right-24<=x<right):return self.emit(5)
        if t[5]==32767:return self.emit(6)
        if t[4]==2:t[6:10]=MAX;t[4]=3
        else:t[6:10]=t[10:14];t[4]=2
        t[5]+=1
        return self.emit(1,t,2)
    def table(self):return [w for row in self.rows for w in row]

def assembled(source=None):
    raw=SOURCE.read_text() if source is None else source
    src=['@AES_WINDOW_CALL','0;JMP','(RETURN)','@RETURN','0;JMP']+raw.splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)]
    assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels

class Guarded(Hack):
    def __init__(self,last,active,records):
        super().__init__();self.ram[:]=[SENTINEL]*len(self.ram);self.ram[60:62]=[last,active]
        self.ram[BASE:BASE+N]=[w for row in records for w in row];self.writes=[]
    def read(self,a):
        a&=32767;assert 32<=a<=61 or 80<=a<=99 or BASE<=a<BASE+N,(self.pc,a,'read')
        return super().read(a)
    def write(self,a,v):
        a&=32767;assert 41<=a<=61 or 80<=a<=99 or BASE<=a<BASE+N,(self.pc,a,'write')
        self.writes.append(a);super().write(a,v)

def fixtures():
    R=request;zero=[[0]*16 for _ in range(4)]
    def f(seq,last=0,active=0,rows=zero):return last,active,rows,seq
    rect=(20,40,400,300)
    # Exact titlebar boundaries, two modes and original geometry.
    yield f([R(1,flags=3,rect=rect),R(2,handle=1,rev=1),
        *[R(5,handle=1,rev=2,rect=(x,y,0,0)) for x,y in ((371,40),(396,64),(420,40),(396,39),(419,40))],
        R(5,handle=1,rev=2,rect=(372,40,0,0)),R(5,handle=1,rev=2,rect=(820,26,0,0)),
        R(3,handle=1),R(4,handle=1,flags=1,rev=3),R(5,handle=1,rev=3,rect=(806,49,0,0)),
        R(5,handle=1,rev=4,rect=(420,41,0,0)),R(5,handle=1,rev=4,rect=(396,40,0,0)),
        R(6,handle=1,rev=3),R(6,handle=1,rev=4),R(3,handle=1),R(1,flags=1,rect=rect),R(2,handle=2,rev=1),R(3,owner=2,handle=2)])
    # A programmatic resize must replace the saved normal rectangle; exact
    # right/bottom work-area boundary, dormant and stale click rejection.
    yield f([R(1,flags=3,rect=rect),R(5,handle=1,rev=1,rect=(399,40,0,0)),
             R(2,handle=1,rev=1),R(7,handle=1,rev=2,rect=(701,324,153,130)),
             R(5,handle=1,rev=3,rect=(806,324,0,0)),R(5,handle=1,rev=3,rect=(806,26,0,0)),
             R(7,handle=1,rev=4,rect=rect),R(5,handle=1,rev=4,rect=(806,26,0,0)),
             R(3,handle=1),R(5,handle=1,rev=5,rect=(853,347,0,0)),
             R(6,handle=1,rev=5)])
    # Four dormant descriptors and one active window; recycle slot, never a handle.
    yield f([*[R(1,owner=i+1,flags=i,rect=(i,26,72+i,48)) for i in range(4)],
             R(1,rect=rect),R(2,owner=3,handle=3,rev=1),R(2,handle=1,rev=1),
             R(6,owner=2,handle=2,rev=1),R(1,owner=4,rect=rect),R(6,owner=3,handle=3,rev=2),
             R(2,owner=4,handle=5,rev=1),R(3,owner=2,handle=2)])
    for flags in (0,1,2,3,4,32768,65535):
        yield f([R(1,flags=flags,rect=rect),R(2,handle=1,rev=1),R(5,handle=1,rev=2,rect=(419,40,0,0)),
                 R(4,handle=1,rev=2,flags=flags),R(3,handle=1)])
    for field in range(4):
        for v in (0,25,26,47,48,71,72,453,454,479,480,853,854,855,32767,32768,65535):
            q=list(rect);q[field]=v;yield f([R(1,flags=3,rect=q)])
    for owner in (0,32768,65535):yield f([R(1,owner=owner,flags=3,rect=rect),R(3,owner=owner,handle=1)])
    yield f([R(1,flags=3,rect=rect),R(6,handle=32767,rev=1),R(1,flags=3,rect=rect)],last=32766)
    row=[1,14,1,3,2,32767,*rect,*rect,0,0]
    yield f([R(3,handle=14),R(4,handle=14,flags=3,rev=32767),R(4,handle=14,flags=1,rev=32767),
             R(5,handle=14,rev=32767,rect=(372,40,0,0)),R(5,handle=14,rev=32767,rect=(419,40,0,0)),
             R(7,handle=14,rev=32767,rect=MAX),R(6,handle=14,rev=32767)],last=14,active=14,rows=[row,*zero[1:]])
    rng=random.Random(161607)
    for _ in range(40):
        m=Oracle();seq=[]
        for i in range(24):
            op=rng.randrange(1,9);t=rng.choice(m.rows);owner=t[2] if t[0] and rng.random()<.85 else rng.randint(1,4)
            handle=t[1] if op!=1 and rng.random()<.9 else 0;rev=t[5] if rng.random()<.9 else 0
            r=(rng.randrange(0,400),rng.randrange(26,200),rng.randrange(72,450),rng.randrange(48,250))
            if op==5 and t[0]:
                x,y,w,h=t[6:10];r=(x+w-rng.choice((0,1,23,24,25,47,48,49)),y+rng.choice((-1,0,23,24)),0,0)
            q=R(op,owner,handle,rng.randrange(4),r,rev)
            if op==1:q[2]=0
            seq.append(q);m.call(q)
        yield f(seq)

def verify(source=None):
    rom,labels=assembled(source);calls=cycles=0;by_op={}
    for last,active,rows,seq in fixtures():
        model=Oracle(last,active,rows);cpu=Guarded(last,active,rows)
        for req in seq:
            cpu.ram[32:41]=req;before=cpu.ram[:];cpu.writes=[]
            expected=model.call(req);count=run(cpu,rom,labels,'AES_WINDOW_CALL',10000)
            got=cpu.ram[41:60]
            assert got==expected,(req,got,expected)
            assert cpu.ram[60:62]==[model.last,model.active] and cpu.ram[BASE:BASE+N]==model.table(),(req,cpu.ram[60:62],model.last,model.active,cpu.ram[BASE:BASE+N],model.table())
            assert cpu.ram[:41]==before[:41] and cpu.ram[62:80]==before[62:80] and cpu.ram[100:BASE]==before[100:BASE] and cpu.ram[BASE+N:]==before[BASE+N:]
            if expected[0]!=1:assert not any(a in (60,61) or BASE<=a<BASE+N for a in cpu.writes),'state write on rejection'
            b=by_op.setdefault(req[0],dict(calls=0,total=0,max=0));b['calls']+=1;b['total']+=count;b['max']=max(b['max'],count)
            calls+=1;cycles+=count
    out=dict(calls=calls,guest_retirements=cycles,rom_words=len(rom)-4,by_op=by_op)
    print('PASS native Window table',json.dumps(out));return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--red',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args()
    o=verify('(AES_WINDOW_CALL)\n@RETURN\n0;JMP\n' if a.red else None)
    if a.out:a.out.write_text(json.dumps(o,indent=2)+'\n')

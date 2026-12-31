"""Independent programmable Window/drag model and native exact-state oracle."""
import argparse,json,random
from pathlib import Path
from atlas_atx3_banked import first_pass,second_pass,ROOT
from hack_ref import Hack
from test_atx3_gui_font import run
from test_atlas_aes_window import Oracle as BaseOracle, geometry, MAX, SOURCE, SENTINEL

MOVABLE=4;RESIZABLE=8
def request(op,owner=1,handle=0,flags=0,rect=(0,0,0,0),rev=0,mins=(72,48),seq=0):
    return [op,owner,handle,flags,*rect,rev,*mins,seq]
def valid_mins(a,b):return 72<=a<=854 and 48<=b<=428
def clamp(x,a,b):return min(max(x,a),b)
def hit(row,x,y):
    _,_,_,f,_,_,l,t,w,h,*_=row;r=l+w;b=t+h
    if not(l<=x<r and t<=y<b):return 0
    k=0
    if f&8:
        if x<l+5:k|=2
        if x>=r-5:k|=4
        if y<t+5:k|=8
        if y>=b-5:k|=16
    if k:return k
    if y<t+24 and x>=r-24*(bool(f&1)+bool(f&2)):return 0
    return 1 if f&4 and y<t+24 else 0
def project(c,x,y,mins):
    kind=c[4];sx,sy=c[5:7];l,t,w,h=c[7:11];r=l+w;b=t+h;mw,mh=mins
    dx=x-sx;dy=y-sy
    if kind==1:return [clamp(l+dx,0,854-w),clamp(t+dy,26,454-h),w,h]
    if kind&2:l=clamp(l+dx,0,r-mw)
    if kind&4:r=clamp(r+dx,l+mw,854)
    if kind&8:t=clamp(t+dy,26,b-mh)
    if kind&16:b=clamp(b+dy,t+mh,454)
    return [l,t,r-l,b-t]

class Oracle(BaseOracle):
    def __init__(self,last=0,active=0,records=None,capture=None):
        super().__init__(last,active,records);self.capture=list(capture or [0]*16)
    def call(self,req):
        op,owner,handle,flags,x,y,w,h,rev,mw,mh,seq=req;r=[x,y,w,h];c=self.capture
        if op not in range(1,15) or not 1<=owner<=32767:return self.emit(2)
        if op==1:
            if c[0]:return self.emit(3)
            if handle or flags>15 or not geometry(r) or not valid_mins(mw,mh) or w<mw or h<mh:return self.emit(2)
            free=next((i for i,t in enumerate(self.rows) if not t[0]),None)
            if free is None:return self.emit(7)
            if self.last>=32767:return self.emit(6)
            self.last+=1;t=[1,self.last,owner,flags,1,1,*r,*r,mw,mh];self.rows[free]=t
            return self.emit(1,t)
        if not 1<=handle<=32767:return self.emit(4)
        t=next((t for t in self.rows if t[0]==1 and t[1]==handle and t[2]==owner),None)
        if t is None:
            if op in (10,11,12) and c[0] and c[1:3]==[handle,owner]:c[:]=[0]*16
            return self.emit(4)
        if op==3:return self.emit(1,t)
        if op==14:
            if c[0]:return self.emit(3)
            if rev!=t[5]:return self.emit(4)
            if t[4]!=2 or self.active!=handle:return self.emit(3)
            if not(0<=x<854 and 0<=y<480 and 0<=seq<=16383):return self.emit(2)
            k=hit(t,x,y)
            if not k:return self.emit(5)
            if rev==32767:return self.emit(6)
            return self.emit(1,t,16+k)
        if op in (5,13):
            if c[0]:return self.emit(3)
            if rev!=t[5]:return self.emit(4)
            if t[4] not in (2,3) or self.active!=handle:return self.emit(3)
            l,top,w0,_=t[6:10];right=l+w0
            if not(l<=x<right and top<=y<top+24):return self.emit(5)
            # On resizable normal windows the 5px exterior frame wins,
            # even at corners overlapping an interior title button.
            if t[4]==2 and t[3]&8 and (x<l+5 or x>=right-5 or y<top+5):return self.emit(5)
            if t[3]&1 and x>=right-24:return self.emit(1,t,1)
            if t[3]&1:right-=24
            if t[3]&2 and right-24<=x<right:
                if op==13:return self.emit(1,t,2)
                if rev==32767:return self.emit(6)
                if t[4]==2:t[6:10]=MAX;t[4]=3
                else:t[6:10]=t[10:14];t[4]=2
                t[5]+=1;return self.emit(1,t,2)
            return self.emit(5)
        if op>=9:
            if op==9:
                if c[0]:return self.emit(3)
                if rev!=t[5]:return self.emit(4)
                if t[4]!=2 or self.active!=handle:return self.emit(3)
                if not(0<=x<854 and 0<=y<480 and 0<=seq<=16383):return self.emit(2)
                k=hit(t,x,y)
                if not k:return self.emit(5)
                if rev==32767:return self.emit(6)
                c[:]=[1,handle,owner,rev,k,x,y,*t[6:10],*t[6:10],seq]
                return self.emit(1,t,3)
            if not c[0]:return self.emit(3)
            if c[1:3]!=[handle,owner]:return self.emit(4)
            if c[0]!=1 or rev!=t[5] or rev!=c[3]:
                c[:]=[0]*16;return self.emit(4)
            if t[4]!=2 or self.active!=handle:
                c[:]=[0]*16;return self.emit(3)
            if op==12:
                c[:]=[0]*16;return self.emit(1,t,4)
            if (c[7:11]!=t[6:10] or c[4] not in (1,2,4,8,16,10,12,18,20)
                or not (t[3]&(4 if c[4]==1 else 8))
                or not 0<=c[5]<854 or not 0<=c[6]<480 or not 0<=c[15]<=16383):
                c[:]=[0]*16;return self.emit(4)
            if not(0<=x<854 and 0<=y<480 and 0<=seq<=16383):
                c[:]=[0]*16;return self.emit(2)
            if seq!=((c[15]+1)&16383):
                c[:]=[0]*16;return self.emit(4)
            pr=project(c,x,y,t[14:16]);c[11:15]=pr;c[15]=seq
            if op==10:return self.emit(1,t,3)
            if pr!=t[6:10]:
                if rev==32767:c[:]=[0]*16;return self.emit(6)
                t[6:10]=pr;t[10:14]=pr;t[5]+=1
            c[:]=[0]*16;return self.emit(1,t,2)
        if c[0]:return self.emit(3)
        if rev!=t[5]:return self.emit(4)
        if op==4:
            if flags>15:return self.emit(2)
            if t[4]==3 and not flags&2:return self.emit(3)
            if flags==t[3]:return self.emit(1,t)
            if t[5]==32767:return self.emit(6)
            t[3]=flags;t[5]+=1;return self.emit(1,t)
        if op==7:
            if t[4]==3:return self.emit(3)
            if not geometry(r) or w<t[14] or h<t[15]:return self.emit(2)
            l,top,ow,oh=t[6:10]
            if (w!=ow or h!=oh) and not t[3]&8:return self.emit(3)
            if not t[3]&4 and ((x!=l and (w==ow or x+w!=l+ow)) or (y!=top and (h==oh or y+h!=top+oh))):return self.emit(3)
            if t[5]==32767:return self.emit(6)
            t[6:10]=r;t[10:14]=r;t[5]+=1;return self.emit(1,t)
        if op==8:
            if not valid_mins(mw,mh) or t[12]<mw or t[13]<mh:return self.emit(2)
            if [mw,mh]==t[14:16]:return self.emit(1,t)
            if t[5]==32767:return self.emit(6)
            t[14:16]=[mw,mh];t[5]+=1;return self.emit(1,t)
        return super().call(req[:9])

def assembled(source=None,red=False):
    if source is None:
        if red:source=SOURCE.read_text()
        else:
            from atlas_aes_window_drag import source as transformed
            source=transformed()
    src=['@AES_WINDOW_CALL','0;JMP','(RETURN)','@RETURN','0;JMP']+source.splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels
class Guarded(Hack):
    def __init__(self,last=0,active=0,records=None,capture=None):
        super().__init__();self.ram[:]=[SENTINEL]*len(self.ram);self.ram[60:62]=[last,active];self.ram[64:80]=capture or [0]*16
        self.ram[512:576]=[v for r in (records or [[0]*16 for _ in range(4)]) for v in r];self.writes=[]
    def read(self,a):
        a&=32767;assert 32<=a<=99 or 110<=a<=119 or 512<=a<=575,(self.pc,a,'read')
        return super().read(a)
    def write(self,a,v):
        a&=32767;assert 41<=a<=61 or 64<=a<=99 or 111<=a<=119 or 512<=a<=575,(self.pc,a,'write')
        self.writes.append(a);super().write(a,v)

def fixtures():
    R=request;zero=[[0]*16 for _ in range(4)];rect=(200,100,400,260)
    def f(seq,last=0,active=0,rows=zero,c=None):return last,active,rows,c or [0]*16,seq
    def initial(flags=15,mins=(120,80)):
        return [R(1,flags=flags,rect=rect,mins=mins),R(2,handle=1,rev=1)]
    def drag(op,x,y,seq=0,rev=2,owner=1,handle=1):return R(op,owner,handle,rect=(x,y,0,0),rev=rev,seq=seq)
    # titlebar move, ghost updates do not alter row; final release from
    # original, exactly once; next drag starts from updated geometry.
    yield f(initial()+[drag(9,220,110,16382),drag(10,300,140,16383),R(3,handle=1),
        R(4,handle=1,rev=2,flags=3),drag(10,330,150,0),drag(11,853,479,1),
        drag(11,400,300,2),R(3,handle=1),drag(9,460,203,10,3),
        drag(12,0,0,0,3),R(3,handle=1)])
    # Every edge/corner: extreme clamp and return from original, not cumulative.
    for x,y in ((200,200),(599,200),(400,100),(400,359),
                (200,100),(599,359),(200,359),(599,100)):
        # top-right with controls is intentionally reserved; use no close/max.
        yield f(initial(12)+[drag(9,x,y,5),drag(10,0,0,6),drag(10,853,479,7),drag(11,400,200,8),R(3,handle=1)])
    # Five-pixel edge is exact: x=right-5 is resize, right-6 is not,
    # including hover. For normal opening with no title buttons, query
    # every edge/corner and its neighboring pixel.
    yield f(initial(12)+[R(14,handle=1,rev=2,rect=(595,200,0,0)),
        R(14,handle=1,rev=2,rect=(594,200,0,0)),R(14,handle=1,rev=2,rect=(204,200,0,0)),
        R(14,handle=1,rev=2,rect=(205,200,0,0)),R(14,handle=1,rev=2,rect=(400,355,0,0)),
        R(14,handle=1,rev=2,rect=(400,354,0,0)),R(14,handle=1,rev=2,rect=(400,104,0,0)),
        R(14,handle=1,rev=2,rect=(400,105,0,0))])
    # minimum size anchored to opposing edges, programmatic flag and min setter.
    yield f(initial()+[drag(9,200,150,0),drag(10,599,150,1),drag(11,599,150,2),
        R(8,handle=1,rev=3,mins=(121,80)),R(8,handle=1,rev=3,mins=(72,48)),
        R(4,handle=1,rev=4,flags=3),R(7,handle=1,rev=5,rect=(0,26,120,260)),
        R(7,handle=1,rev=5,rect=(480,100,118,260)),R(4,handle=1,rev=5,flags=11),
        R(7,handle=1,rev=6,rect=(470,100,130,260)),R(7,handle=1,rev=7,rect=(469,100,130,260)),
        R(4,handle=1,rev=7,flags=7),R(7,handle=1,rev=8,rect=(10,30,130,260)),
        R(7,handle=1,rev=9,rect=(10,30,131,260))])
    # All four corners stay reachable even with both controls visible.
    yield f(initial()+[R(14,handle=1,rev=2,rect=(599,100,0,0)),drag(9,599,100,0),
        drag(12,0,0,0),R(13,handle=1,rev=2,rect=(599,100,0,0)),
        R(5,handle=1,rev=2,rect=(599,100,0,0)),
        R(14,handle=1,rev=2,rect=(588,112,0,0)),R(13,handle=1,rev=2,rect=(588,112,0,0)),
        R(14,handle=1,rev=2,rect=(250,110,0,0)),R(14,handle=1,rev=2,rect=(599,359,0,0))])
    # Control priority inside border and property gates; maximize never draggable.
    for flags in range(16):
        yield f(initial(flags)+[drag(9,599,100,1),drag(12,0,0,2),drag(9,575,110,3),drag(12,0,0,4),
            drag(9,250,110,5),drag(11,260,120,6),drag(9,200,200,7),drag(12,0,0,8)])
    yield f(initial()+[R(5,handle=1,rev=2,rect=(560,110,0,0)),drag(9,100,35,0,3),
        R(8,handle=1,rev=3,mins=(401,80)),R(8,handle=1,rev=3,mins=(100,80)),
        R(5,handle=1,rev=4,rect=(810,30,0,0)),R(3,handle=1)])
    # Probing title controls is read-only and uses the same native hit
    # geometry as CLICK. The trusted adapter will click only on a matching
    # down/up action and current revision.
    yield f(initial()+[R(13,handle=1,rev=2,rect=(550,110,0,0)),
        R(13,handle=1,rev=2,rect=(552,110,0,0)),R(13,handle=1,rev=2,rect=(576,123,0,0)),
        R(13,handle=1,rev=2,rect=(576,124,0,0)),R(13,handle=1,rev=1,rect=(576,110,0,0)),
        R(13,owner=2,handle=1,rev=2,rect=(576,110,0,0)),drag(9,220,110,1),
        R(13,handle=1,rev=2,rect=(576,100,0,0)),R(6,handle=1,rev=2),drag(12,0,0,0),
        R(5,handle=1,rev=2,rect=(552,110,0,0)),R(13,handle=1,rev=3,rect=(830,30,0,0)),
        R(6,handle=1,rev=3),R(1,flags=15,rect=rect,mins=(120,80)),R(2,handle=2,rev=1)])
    # Two distinct owners and an occupied capture; invalid foreign handoff
    # is not allowed to clear or commit the original owner's transaction.
    yield f(initial()+[R(1,owner=2,flags=15,rect=rect),drag(9,220,110,1),
        R(2,owner=2,handle=2,rev=1),R(10,owner=2,handle=2,rev=1,rect=(400,200,0,0),seq=2),
        drag(10,300,150,2),drag(11,300,150,3),R(6,handle=1,rev=3),R(2,owner=2,handle=2,rev=1)])
    # Gap/duplicate/foreign/stale data, explicit cancel, malformed values.
    for bad in (drag(10,300,110,7),drag(10,300,110,0),drag(11,65535,110,1),
                drag(11,300,65535,1),drag(10,300,110,65535),drag(10,300,110,1,3),
                drag(10,300,110,1,owner=2),drag(10,300,110,1,handle=2),drag(12,0,0,123)):
        yield f(initial()+[drag(9,230,110,0),bad,R(3,handle=1),drag(12,0,0,0),R(3,handle=1)])
    for mins in ((0,48),(71,48),(72,47),(855,48),(72,429),(32768,48),(72,65535),(401,80),(120,261)):
        yield f([R(1,flags=15,rect=rect,mins=mins),*initial(),R(8,handle=1,rev=2,mins=mins)])
    t=[1,10,1,15,2,32767,*rect,*rect,120,80]
    yield f([drag(9,240,110,1,32767,handle=10),R(8,handle=10,rev=32767,mins=(121,81))],32767,10,[t,*zero[1:]])
    # Inject a stale/invalid captured receipt or missing row. The same
    # trusted owner/handle can abort; foreign input may not clear.
    t=[1,1,1,15,2,2,*rect,*rect,120,80]
    cap=[1,1,1,2,1,220,110,*rect,*rect,0]
    for index,value in ((0,2),(4,3),(5,65535),(6,480),(7,201),(15,65535)):
        bad=cap[:];bad[index]=value
        yield f([drag(10,300,150,1),R(3,handle=1)],1,1,[t,*zero[1:]],bad)
    yield f([drag(10,300,150,1,owner=2),drag(10,300,150,1)],1,0,zero,cap)
    rng=random.Random(1622)
    for _ in range(90):
        model=Oracle();seq=initial(rng.randrange(16),(rng.randrange(72,390),rng.randrange(48,250)))
        for q in seq:model.call(q)
        for i in range(30):
            t=model.rows[0];rev=t[5];c=model.capture
            if c[0]:
                op=rng.choice((10,10,10,11,12));q=drag(op,rng.randrange(854),rng.randrange(480),(c[15]+1)&16383,rev)
                if rng.random()<.05:q[11]=(q[11]+2)&16383
            else:
                x,y,w,h=t[6:10];xx=rng.choice((x,x+2,x+10,x+w-1,x+w-30,x+w//2));yy=rng.choice((y,y+2,y+12,y+h-1,y+h//2))
                q=drag(9,xx,yy,rng.randrange(16384),rev)
                if rng.random()<.13:q=R(4,handle=1,rev=rev,flags=rng.randrange(16))
            seq.append(q);model.call(q)
        yield f(seq)

def verify(source=None,red=False):
    rom,l=assembled(source,red);calls=cycles=0;by_op={};statuses={};events={}
    for last,active,rows,cap,seq in fixtures():
        model=Oracle(last,active,rows,cap);cpu=Guarded(last,active,rows,cap)
        for req in seq:
            cpu.ram[32:41]=req[:9];cpu.ram[62:64]=req[9:11];cpu.ram[110]=req[11];before=cpu.ram[:];cpu.writes=[]
            expected=model.call(req);count=run(cpu,rom,l,'AES_WINDOW_CALL',20000)
            got=cpu.ram[41:60];assert got==expected,(req,got,expected)
            assert cpu.ram[60:62]==[model.last,model.active] and cpu.ram[64:80]==model.capture and cpu.ram[512:576]==model.table(),(req,cpu.ram[64:80],model.capture,cpu.ram[512:576],model.table())
            assert cpu.ram[:41]==before[:41] and cpu.ram[62:64]==before[62:64] and cpu.ram[100:111]==before[100:111] and cpu.ram[120:512]==before[120:512] and cpu.ram[576:]==before[576:]
            if expected[0]!=1 or req[0] in (3,9,10,12,13,14):assert not any(a in (60,61) or 512<=a<=575 for a in cpu.writes),'object write before successful release'
            b=by_op.setdefault(req[0],dict(calls=0,total=0,max=0));b['calls']+=1;b['total']+=count;b['max']=max(b['max'],count)
            statuses[expected[0]]=statuses.get(expected[0],0)+1;events[expected[2]]=events.get(expected[2],0)+1;calls+=1;cycles+=count
    out=dict(calls=calls,guest_retirements=cycles,rom_words=len(rom)-4,by_op=by_op,statuses=statuses,events=events);print('PASS native drag',json.dumps(out));return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--red',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args();o=verify(red=a.red)
    if a.out:a.out.write_text(json.dumps(o,indent=2)+'\n')

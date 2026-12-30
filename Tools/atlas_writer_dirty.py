"""GFX2a isolated two-surface reference planner; not a guest API or MMIO driver.

Receipt inputs are invented trusted-driver objects for offline evaluation.
Only that driver could establish/withdraw surface generations and guarantee
the retired front has drained. This module cannot establish that authority.
"""
from dataclasses import dataclass

W,H,STRIDE=854,480,427
NWORDS=H*STRIDE
COLOR=0x16

def integer(x):return type(x) is int

def caret_words(rect):
    """Pixel masks in the logical 854x480 surface, high byte on the left."""
    if len(rect)!=4 or not all(integer(x) for x in rect):raise ValueError('rectangle')
    x,y,w,h=rect
    if w!=2 or not 1<=h<=32 or not 0<=x<=W-w or not 0<=y<=H-h:
        raise ValueError('caret outside bounded surface')
    masks={}
    for yy in range(y,y+h):
        for xx in range(x,x+w):
            a=yy*STRIDE+xx//2
            masks[a]=masks.get(a,0)|(0xff if xx&1 else 0xff00)
    return masks

@dataclass(frozen=True)
class Frame:
    target:int
    frame:tuple
    font:tuple
    fontBank:int
    ascent:int
    lineHeight:int
    top:int
    cols:int
    rows:int
    stride:int
    rect:tuple
    color:int
    caret:int
    mode:int
    identity:int
    syntax:int
    menu:int
    quarantine:int

    @classmethod
    def from_capture(cls,d):
        return cls(**{k:tuple(d[k]) if k in ('frame','font','rect') else d[k] for k in cls.__dataclass_fields__})

    def key(self):
        """Exact static renderer inputs except one validated TEXTVIEW caret."""
        f=self.frame
        if not (self.target in (0,1) and self.mode==2 and self.identity==2
                and self.syntax==self.menu==self.quarantine==0 and self.stride==14
                and self.color==COLOR and self.fontBank in (0,1)
                and 1<=self.ascent<=16 and self.ascent<=self.lineHeight<=32
                and len(self.font)==2003 and self.font[6:8]==(self.ascent,self.lineHeight)
                and len(f)>=260 and 0<f[0]<=32 and f[2:4]==(1,2)
                and 0<=f[1]<=3504 and len(f)==260+f[1]):
            raise ValueError('unqualified writer frame')
        views=[i for i in range(4,4+8*f[0],8) if f[i]==37]
        if len(views)!=1:raise ValueError('expected one view')
        i=views[0]
        _,x,y,w,h,caret,off,n=f[i:i+8]
        line=max(17,self.lineHeight)
        if not (0<=x<=W-w and 0<=y<=H-h and 22<=w<=W and 8+line<=h<=H
                and 0<=caret<=n and caret==self.caret and 0<=off<=f[1]-n
                and self.cols==(w-8)//14 and self.rows==(h-8)//line):
            raise ValueError('view geometry or caret')
        row=col=0
        for char in f[260+off:260+off+caret]:
            if col==self.cols:row+=1;col=0
            if char==10:row+=1;col=0
            else:col+=1
        if col==self.cols:row+=1;col=0
        top=max(0,row-self.rows+1)
        if self.top!=top or self.rect!=(x+4+14*col,y+4+(row-top)*line,2,line):
            raise ValueError('inconsistent native caret')
        caret_words(self.rect)
        return (f[:i+5]+(0,)+f[i+6:],self.font,self.fontBank,
                self.ascent,self.lineHeight,self.top,self.cols,self.rows,self.stride)

@dataclass(frozen=True)
class Receipt:
    frame:Frame
    generation:int
    epoch:int
    underlay:tuple # owned exact pre-caret bits (not entire neighbor words)
    @classmethod
    def capture(cls,frame,generation,epoch,paper):
        frame.key()
        if len(paper)!=NWORDS:raise ValueError('surface size')
        return cls(frame,generation,epoch,tuple((a,m,paper[a]&m) for a,m in caret_words(frame.rect).items()))
    def valid(self):
        expected=tuple(caret_words(self.frame.rect).items())
        return (tuple((a,m) for a,m,_ in self.underlay)==expected
                and all(integer(v) and 0<=v<=65535 and v&~m==0 for _,m,v in self.underlay))

def plan(back,front,current,*,epoch,target_generation,front_generation,drained):
    """Return bounded masked writes or None (full draw); no physical authority.

    Distinct known complete surfaces, same static scene, exact epoch and
    generations, acknowledged retired scanout + exclusive ownership required.
    The back receipt, never the active-front receipt, supplies saved underlay.
    Empty tuple is a present-only candidate, not an instruction to skip ACK.
    """
    try:
        if not (drained is True and all(integer(x) and 0<x<=0xffffffff for x in
                    (epoch,target_generation,front_generation))
                and target_generation!=front_generation
                and back.epoch==front.epoch==epoch
                and back.generation==target_generation and front.generation==front_generation
                and back.frame.target==current.target!=front.frame.target
                and back.frame.key()==front.frame.key()==current.key()
                and back.valid() and front.valid()):
            return None
        if back.frame.rect==current.rect:return ()
        paint=tuple((a,m,0x1616&m) for a,m in caret_words(current.rect).items())
        return back.underlay+paint
    except (ValueError,TypeError,AttributeError,IndexError):
        return None

def replay(words,operations):
    if len(words)!=NWORDS:raise ValueError('surface size')
    words=list(words)
    for a,m,v in operations:
        if not (0<=a<NWORDS and m in (255,65280,65535) and v&~m==0):
            raise ValueError('packed word operation')
        words[a]=(words[a]&~m)|v
    return tuple(words)

def stage_repair(words,operations,back,current,next_generation,epoch):
    """Fixture-only stages a *pending* new receipt from target underlay.

    No front read or oracle paper input. Caller must publish only after
    completed PRESENT and stop using both receipts on uncertain ownership.
    """
    if not (integer(next_generation) and back.generation<next_generation<=0xffffffff
            and epoch==back.epoch and back.frame.target==current.target
            and back.frame.key()==current.key() and back.valid()):
        raise ValueError('stale staging')
    if back.frame.rect==current.rect:
        if operations!=():raise ValueError('present-only work')
        return words,Receipt(current,next_generation,epoch,back.underlay)
    paint=tuple((a,m,0x1616&m) for a,m in caret_words(current.rect).items())
    if operations!=back.underlay+paint:raise ValueError('unexpected staged operations')
    erased=replay(words,back.underlay)
    receipt=Receipt.capture(current,next_generation,epoch,erased)
    return replay(erased,paint),receipt

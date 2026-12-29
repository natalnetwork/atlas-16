"""Bounded ATX3 interactive reference, independent of ATX1/2 and physical I/O."""
from dataclasses import dataclass
import struct
TEXT,GUI,BOTH=1,2,3
START,KEY,ACTION,MODE=0,1,2,3
HEADER=24
MAX_CODE=(4096-HEADER)//4
MAX_BUDGET=32767
MAX_MEMORY=2048
class AppError(ValueError):
    def __init__(self,code):
        super().__init__(code);self.code=code

@dataclass(frozen=True)
class App:
    flags:int
    text_entry:int
    gui_entry:int
    memory_words:int
    budget:int
    code:tuple

@dataclass(frozen=True)
class TextView:
    text:str
    caret:int

@dataclass(frozen=True)
class Label:
    x:int
    y:int
    text:str

@dataclass(frozen=True)
class Button:
    x:int
    y:int
    w:int
    h:int
    action:int
    text:str

@dataclass(frozen=True)
class Frame:
    mode:int
    labels:tuple
    buttons:tuple
    viewport:tuple|None
    view:TextView|None

def encode(code,flags,text_entry,gui_entry,memory_words,budget):
    return struct.pack("<4s10H",b"ATX3",3,HEADER,len(code),flags,text_entry,gui_entry,memory_words,budget,0,0)+b"".join(struct.pack("<HH",*i) for i in code)

def decode(image,*,editor_services=False,editor_open=False):
    if not isinstance(image,bytes) or not HEADER<=len(image)<=4096:raise AppError("APP_FORMAT")
    magic,version,header,n,flags,t,g,mem,budget,r0,r1=struct.unpack_from("<4s10H",image)
    if (magic!=b"ATX3" or version!=3 or header!=HEADER or not 1<=n<=MAX_CODE or flags not in (TEXT,GUI,BOTH)
        or not 1<=mem<=MAX_MEMORY or not 1<=budget<=MAX_BUDGET or r0 or r1 or len(image)!=HEADER+4*n
        or (not t<n if flags&TEXT else t!=65535) or (not g<n if flags&GUI else g!=65535)):
        raise AppError("APP_FORMAT")
    code=tuple(struct.iter_unpack("<HH",image[HEADER:]))
    for op,arg in code:
        if op==1:continue
        if op==18:valid=32<=arg<=(41 if editor_services and editor_open else 40 if editor_services else 39)
        elif op in (13,14):valid=arg<n
        elif op in (15,16):valid=arg<64
        else:valid=op in (*range(2,13),19,20,21) and arg==0
        if not valid:raise AppError("APP_FORMAT")
    return App(flags,t,g,mem,budget,code)

def _signed(x):return x if x<32768 else x-65536
def _key(x):return isinstance(x,int) and (x in (8,10,256,257,258,259,260,261,262) or 32<=x<=126)

class AppMachine:
    def __init__(self,image,mode=None,*,editor_services=False,editor_open=False,seed=""):
        self.program=decode(image,editor_services=editor_services,editor_open=editor_open)
        if not isinstance(seed,str) or len(seed)>1024 or any(c!="\n" and not 32<=ord(c)<=126 for c in seed) or seed and not editor_open:raise AppError("APP_MEMORY")
        self.seed=seed
        self.editor_services=editor_services
        self._memory=(0,)*self.program.memory_words;self._locals=(0,)*64
        self.frame=None
        if mode is None:mode=TEXT if self.program.flags&TEXT else GUI
        self._dispatch(mode,START,0)
    @property
    def memory(self):return self._memory
    def key(self,value):
        if not _key(value):raise AppError("APP_EVENT")
        return self._dispatch(self.frame.mode,KEY,value)
    def key_with_indent(self,plan):
        """Reference host equivalent of the opt-in read-only Enter event plan."""
        if not self.editor_services:raise AppError("APP_EVENT")
        values=(1,plan["start"],plan["end"],int(plan["atEnd"]),plan["oldIndent"],plan["targetIndent"],plan["nextIndent"])
        if any(not isinstance(x,int) or not 0<=x<=1024 for x in values) or values[5]>256 or values[6]>256:raise AppError("APP_EVENT")
        return self._dispatch(self.frame.mode,KEY,10,editor_plan=values)
    def action(self,value):
        if self.frame.mode!=GUI or not isinstance(value,int) or value not in {x.action for x in self.frame.buttons}:raise AppError("APP_EVENT")
        return self._dispatch(GUI,ACTION,value)
    def switch(self,mode):
        if mode==self.frame.mode:return self.frame
        return self._dispatch(mode,MODE,0)
    def _dispatch(self,mode,kind,value,editor_plan=None):
        p=self.program
        if mode not in (TEXT,GUI) or not p.flags&mode:raise AppError("APP_MODE")
        pc=p.text_entry if mode==TEXT else p.gui_entry
        memory=list(self._memory);locals_=list(self._locals);stack=[]
        labels=[];buttons=[];view=None;viewport=None;begun=False;sealed=False
        extent=(106,34) if mode==TEXT else (854,480)
        def push(v):
            if len(stack)>=64:raise AppError("APP_STACK")
            stack.append(v&65535)
        def popn(n):
            if len(stack)<n:raise AppError("APP_STACK")
            a=stack[-n:];del stack[-n:];return a
        def addr(a):
            if not 0<=a<len(memory):raise AppError("APP_MEMORY")
            return a
        def string(a,n,cap,multi=False):
            if n>cap or a>len(memory) or n>len(memory)-a:raise AppError("APP_MEMORY")
            chars=memory[a:a+n]
            if any(not (32<=v<=126 or (multi and v==10)) for v in chars):raise AppError("APP_UI")
            return ''.join(map(chr,chars))
        def box(x,y,w,h):
            if not (w>0 and h>0 and x+w<=extent[0] and y+h<=extent[1]):raise AppError("APP_UI")
        for _ in range(p.budget):
            if not 0<=pc<len(p.code):raise AppError("APP_PC")
            op,arg=p.code[pc];pc+=1
            if op==21:
                if stack:raise AppError("APP_STACK")
                if not sealed:raise AppError("APP_UI")
                self._memory=tuple(memory);self._locals=tuple(locals_)
                self.frame=Frame(mode,tuple(labels),tuple(buttons),viewport,view)
                return self.frame
            if op==18:
                if arg<=34:push({32:kind,33:value,34:mode}[arg])
                elif arg==40:
                    index,=popn(1)
                    if index>6:raise AppError("APP_UI")
                    push(editor_plan[index] if editor_plan is not None and kind==KEY and value==10 else 0)
                elif arg==41:
                    if kind!=START or len(memory)<1024:raise AppError("APP_UI")
                    memory[:len(self.seed)]=list(map(ord,self.seed));push(len(self.seed))
                    self.seed=""
                elif arg==35:
                    if begun:raise AppError("APP_UI")
                    begun=True
                elif arg==39:
                    if not begun or sealed:raise AppError("APP_UI")
                    sealed=True
                else:
                    if not begun or sealed or len(labels)+len(buttons)+(view is not None)>=32:raise AppError("APP_UI")
                    if arg==36:
                        x,y,a,n=popn(4);box(x,y,1,1);labels.append(Label(x,y,string(a,n,80)))
                    elif arg==37:
                        x,y,w,h,a,n,caret=popn(7);box(x,y,w,h)
                        if view is not None or caret>n:raise AppError("APP_UI")
                        view=TextView(string(a,n,1024,True),caret);viewport=(x,y,w,h)
                    elif arg==38:
                        x,y,w,h,act,a,n=popn(7);box(x,y,w,h)
                        if mode!=GUI or act==0 or any(b.action==act for b in buttons):raise AppError("APP_UI")
                        buttons.append(Button(x,y,w,h,act,string(a,n,80)))
                continue
            if op==1:push(arg)
            elif op==2:popn(1)
            elif op==3:
                v,=popn(1);push(v);push(v)
            elif op==10:
                v,=popn(1);push(v^65535)
            elif op==13:pc=arg
            elif op==14:
                v,=popn(1)
                if v==0:pc=arg
            elif op==15:push(locals_[arg])
            elif op==16:locals_[arg],=popn(1)
            elif op==19:
                a,=popn(1);push(memory[addr(a)])
            elif op==20:
                a,v=popn(2);memory[addr(a)]=v
            else:
                x,y=popn(2)
                if op==4:push(y);push(x)
                elif op==5:push(x+y)
                elif op==6:push(x-y)
                elif op==7:push(x&y)
                elif op==8:push(x|y)
                elif op==9:push(x^y)
                elif op==11:push(65535 if x==y else 0)
                elif op==12:push(65535 if _signed(x)<_signed(y) else 0)
                else:raise AppError("APP_FORMAT")
        raise AppError("APP_BUDGET")

"""Full native ATX3 typed frame and AtlasEdit acceptance against Python model."""
from test_atx3_native_event import Native,assembled,STATUS,END
from atlas_app import AppMachine,AppError,encode,TEXT,GUI,BOTH,START,KEY,ACTION,MODE
from atlas_edit_app import editor_image
import random

def pushes(*args):return [(1,x) for x in args]
def store(a,v):return pushes(a,v)+[(20,0)]
def item(typ,*a):return pushes(*a)+[(18,typ)]
def label(x=0,y=0,a=0,n=1):return item(36,x,y,a,n)
def view(x=0,y=0,w=1,h=1,a=0,n=1,caret=0):return item(37,x,y,w,h,a,n,caret)
def button(x=0,y=0,w=1,h=1,act=1,a=0,n=1):return item(38,x,y,w,h,act,a,n)
B=[(18,35)]
E=[(18,39),(21,0)]

def run_ui_cases(rom,labels,factory=Native):
    count=cycles=0
    def event(n,a,kind,mode,v):
        nonlocal count,cycles
        try:
            if kind==KEY:a.key(v)
            elif kind==ACTION:a.action(v)
            elif kind==MODE:a.switch(mode)
            else:raise AssertionError(kind)
        except AppError as e:want=STATUS[e.code];o=None
        else:want=1;o=a
        cycles+=n.event(kind,mode,v,want,o);count+=1
    def start(raw,mode):
        nonlocal count,cycles
        n=factory(rom,labels,raw)
        try:a=AppMachine(raw,mode)
        except AppError as e:a=None;want=STATUS[e.code]
        else:want=1
        cycles+=n.event(START,mode,0,want,a);count+=1
        return n,a

    # Genuine, unchanged editor bytecode in all three profile variants.
    for flags in (TEXT,GUI,BOTH):
        m=GUI if flags==GUI else TEXT
        n,a=start(editor_image(flags),m)
        assert a is not None
        for c in "012345\nab\nABCDEFG":event(n,a,KEY,m,ord(c))
        for k in (256,256,261,261,262,262,258,8,257,260,ord("!"),259,10,ord("Z")):event(n,a,KEY,m,k)
        if flags==BOTH:
            event(n,a,MODE,GUI,0);m=GUI
            for id_ in (1,99,2):event(n,a,ACTION,m,id_)
            event(n,a,KEY,m,261);event(n,a,MODE,TEXT,0);m=TEXT
        elif m==GUI:
            for id_ in (1,2,65535):event(n,a,ACTION,m,id_)
        else:event(n,a,ACTION,m,1)
        if flags!=BOTH:event(n,a,MODE,GUI if m==TEXT else TEXT,0)
        rng=random.Random(23+flags)
        for _ in range(24):
            if flags==BOTH and rng.randrange(5)==0:
                m=GUI if m==TEXT else TEXT;event(n,a,MODE,m,0)
            elif m==GUI and rng.randrange(5)==0:event(n,a,ACTION,m,rng.choice((1,2,3)))
            else:event(n,a,KEY,m,rng.choice((8,10,32,65,90,126,256,257,258,259,260,261,262)))
        assert a.frame is not None

    # Copy at call time, not publication time. Reuse address for all item types.
    raw=encode(store(0,65)+B+label()+store(0,66)+view()+store(0,67)+button(act=65535)+store(0,68)+E,GUI,65535,0,1,100)
    n,a=start(raw,GUI);assert a.frame.labels[0].text=="A" and a.frame.view.text=="B" and a.frame.buttons[0].text=="C" and a.memory==(68,)
    event(n,a,ACTION,GUI,65535);event(n,a,ACTION,GUI,1)
    # Zero length at exact memory endpoint; valid unsigned high action ID.
    n,a=start(encode(B+label(x=105,y=33,a=1,n=0)+view(x=105,y=33,a=1,n=0)+E,TEXT,0,65535,1,100),TEXT);assert a is not None
    n,a=start(encode(B+button(x=853,y=479,a=1,n=0,act=32768)+E,GUI,65535,0,1,100),GUI);assert a is not None
    event(n,a,ACTION,GUI,32768)
    # Faults after valid committed frame; preserve exactly previous state/frame.
    good=store(0,65)+B+label()+E
    bads=[
        label(), B+[(18,36)], B+label(x=854),B+label(y=480),
        B+label(x=65535),B+view(w=0),B+view(h=0),B+view(w=32768),
        B+view(x=853,w=2),B+view(y=479,h=2),B+view(x=65535,w=1),
        B+label(a=65535),B+label(a=4,n=1),B+label(a=0,n=81),
        B+view(a=0,n=1025),B+view(n=1,caret=2),B+view(n=65535,caret=32768),
        B+view(n=32768,caret=65535),B+view(caret=32768),B+view()+view(),
        B+button(act=0),B+button(act=32768)+button(act=32768),
        B+button(act=1)+button(act=1),B+store(0,10)+label(),
        B+store(0,127)+view(),B+store(0,65535)+button(),
        B+view(a=4,n=0,caret=1), B+store(0,31)+label(),
        B+[(18,39)]+label(), B+label(a=4,n=0)*32+[(18,36)],
        B+label()+[(18,39)]+pushes(3)+[(21,0)],
    ]
    for bad in bads:
        raw=encode(good+bad+E,BOTH,0,len(good),4,500)
        n,a=start(raw,TEXT);assert a is not None
        event(n,a,MODE,GUI,0)
        assert a.frame.mode==TEXT
        event(n,a,KEY,TEXT,65)
    # GUI-only button forbidden in text regardless of name or action.
    n,a=start(encode(store(0,65)+B+button()+E,TEXT,0,65535,1,100),TEXT);assert a is None
    # Maximum valid complete payload: fill 1024 words with 'A' (native
    # bounded loop), 31 labels ×80 characters + one 1024-character view.
    init=[(1,0),(16,0)]
    loop=len(init)
    init += [(15,0),(1,65),(20,0),(15,0),(1,1),(5,0),(3,0),(16,0),(1,1024),(12,0),(14,0),(13,loop)]
    init[-2]=(14,len(init))
    ops=init+B+label(n=80)*31+view(w=854,h=480,n=1024,caret=1024)+E
    n,a=start(encode(ops,GUI,65535,0,1024,32767),GUI)
    assert a is not None and len(a.frame.labels)==31 and len(a.frame.view.text)==1024
    return count,cycles

def main():
    rom,labels=assembled();count,cycles=run_ui_cases(rom,labels)
    print(f"PASS full native ATX3 UI {count} events, {cycles} Hack instructions, actual AtlasEdit TEXT/GUI/BOTH")
if __name__=="__main__":main()

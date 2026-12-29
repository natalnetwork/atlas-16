"""Bounded mutable APP strings, actual native Hack event interpreter + oracle."""
from pathlib import Path
import json,subprocess,sys
from atlas_app import AppMachine,AppError,TEXT,GUI,BOTH,START,KEY,ACTION,MODE,decode
from test_atx3_native_event import ROOT,Native,assembled,STATUS
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app,BasicError

DEMO=(ROOT/'Software/sdk/TEXTIN.BAS').read_text()
COPY='''APP BOTH
DIM A$(8)
DIM B$(8)
DIM N
ON START
 A$="Ab"
 B$=A$
 A$=A$+"!"
 A$=A$+B$
 A$=A$+CHR$(65)
 N=ASC(A$)
ENDON
ON KEY
 IF EVENTVALUE()=65 THEN
   A$=A$+A$
 ELSE
   A$=LEFT$(A$,LEN(A$)-1)
 ENDIF
ENDON
DRAW TEXT
 LABEL 0,0,A$
 LABEL 0,1,B$
 LABEL 0,2,LEN(A$)
 LABEL 0,3,N
ENDDRAW
DRAW GUI
 LABEL 0,0,A$
 LABEL 0,15,B$
ENDDRAW
'''
LEFT='''APP TEXT
DIM A$(5)
DIM B$(8)
ON START
 B$="Hello!"
 A$=LEFT$(B$,5)
ENDON
ON KEY
 IF EVENTVALUE()=65 THEN
   A$=LEFT$(B$,99)
 ELSE
   A$=LEFT$(A$,0)
 ENDIF
ENDON
DRAW TEXT
 LABEL 0,0,A$
 LABEL 0,1,B$
ENDDRAW
'''
CHAR='''APP TEXT
DIM A$(2)
ON START
 A$=CHR$(65)
ENDON
ON KEY
 A$=A$+CHR$(EVENTVALUE()-32)
ENDON
DRAW TEXT
 LABEL 0,0,A$
ENDDRAW
'''
# Same destination append copies only after length check; whole event rolls back.
ROLLBACK='''APP TEXT
DIM X
DIM A$(2)
ON START
 A$="ab"
ENDON
ON KEY
 X=99
 A$=A$+"c"
ENDON
DRAW TEXT
 LABEL 0,0,A$
 LABEL 0,1,X
ENDDRAW
'''
EDGE='''APP GUI
DIM A$(81)
DIM B$(81)
ON START
 A$="x"
 B$=""
ENDON
ON KEY
 IF EVENTVALUE()=65 THEN
   B$=CHR$(126)
 ELSE
   A$=A$+B$
 ENDIF
ENDON
DRAW GUI
 BUTTON 1,1,80,30,1,A$
 TEXTVIEW 1,40,200,100,B$,0
ENDDRAW
'''
SELF='''APP TEXT
DIM A$(8)
DIM B$(8)
DIM A
ON START
 A$="ab"
 A$=A$+A$
 B$=A$
 A=LEN(A$)
 A$=LEFT$(A$,200)
ENDON
ON KEY
 A$=LEFT$(A$,1)
ENDON
DRAW TEXT
 LABEL 0,0,A$
 LABEL 0,1,B$
 LABEL 0,2,A
ENDDRAW
'''
LONG_LABEL='''APP TEXT
DIM A$(81)
ON START
 A$="safe"
ENDON
ON KEY
 A$="xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
ENDON
DRAW TEXT
 LABEL 0,0,A$
ENDDRAW
'''
MATH='''APP TEXT
DIM A$(8)
DIM B$(8)
DIM N(4)
ON START
 A$=CHR$(130/2)
 A$=A$+CHR$(17*4)
 B$=LEFT$(A$,3/2)
 N(LEN(B$))=ASC(B$)+LEN(A$)
ENDON
DRAW TEXT
 LABEL 0,0,A$
 LABEL 0,1,B$
 LABEL 0,2,N(1)
 LABELU 0,3,LEN(A$)*2
ENDDRAW
'''
NUMERIC_COMPAT='''APP TEXT
DIM LEN(2)
DIM ASC
ON START
 LEN(0)=9
 ASC=LEN(0)
ENDON
DRAW TEXT
 LABEL 0,0,ASC
ENDDRAW
'''
INVALID=[
 'APP TEXT\nDIM A$\nDRAW TEXT\nENDDRAW',
 'APP TEXT\nDIM A$(0)\nDRAW TEXT\nENDDRAW',
 'APP TEXT\nDIM A$(1025)\nDRAW TEXT\nENDDRAW',
 'APP TEXT\nDIM A$(1024)\nDIM B$(1024)\nDRAW TEXT\nENDDRAW',
 'APP TEXT\nDIM A$(2)\nDIM A$(3)\nDRAW TEXT\nENDDRAW',
 'APP TEXT\nDIM CHR$(2)\nDRAW TEXT\nENDDRAW',
 'APP TEXT\nDIM A$(2)\nON START\nA$="abc"\nENDON\nDRAW TEXT\nENDDRAW',
 'APP TEXT\nDIM A$(2)\nON START\nA$=1\nENDON\nDRAW TEXT\nENDDRAW',
 'APP TEXT\nDIM A$(4)\nDIM B$(4)\nON START\nA$=B$+"x"\nENDON\nDRAW TEXT\nENDDRAW',
 'APP TEXT\nDIM A$(2)\nON START\nA$(0)=65\nENDON\nDRAW TEXT\nENDDRAW',
 'APP TEXT\nDIM A$(2)\nDRAW TEXT\nLABELU 0,0,A$\nENDDRAW',
 'APP TEXT\nDIM A$(2)\nDRAW TEXT\nLABEL 0,0,LEN(B$)\nENDDRAW',
 'APP TEXT\nDIM A$(2)\nON START\nA$=LEFT$(A$)\nENDON\nDRAW TEXT\nENDDRAW',
 'APP TEXT\nDIM A$(2)\nON START\nA$=A$+CHR$(1)+CHR$(2)\nENDON\nDRAW TEXT\nENDDRAW',
]
def cases():
    sources=[DEMO,COPY,LEFT,CHAR,ROLLBACK,EDGE,NUMERIC_COMPAT,SELF,LONG_LABEL,MATH]
    # independent simple programs with mixed literal/variable/self appends
    for n in (1,2,4,8,24,80,1024):
        sources.append(f'APP TEXT\nDIM A$({n})\nON START\nA$=""\nA$=CHR$(65)\nENDON\nDRAW TEXT\nTEXTVIEW 0,0,20,3,A$,0\nENDDRAW')
    return sources,INVALID

def random_cases():
    import random
    rng=random.Random(1625)
    alphabet="ABCxyz0129"
    for _ in range(24):
        x=''.join(rng.choice(alphabet) for _ in range(rng.randrange(0,8)))
        y=''.join(rng.choice(alphabet) for _ in range(rng.randrange(0,8)))
        ncut=rng.randrange(0,20)
        src=f'APP TEXT\nDIM A$(16)\nDIM B$(16)\nON START\nA$="{x}"\nB$="{y}"\nA$=A$+B$\nB$=LEFT$(A$,{ncut})\nENDON\nDRAW TEXT\nLABEL 0,0,A$\nLABEL 0,1,B$\nENDDRAW'
        yield src,[x+y,(x+y)[:ncut]]

def run_cases(rom,labels,factory=Native):
    count=cycles=0
    def make(src,mode=TEXT):
        nonlocal count,cycles
        raw=compile_app(src);p=decode(raw);assert p.memory_words<=2048 and (len(raw)-24)//4<=1018
        app=AppMachine(raw,mode);n=factory(rom,labels,raw);cycles+=n.event(START,mode,0,1,app);count+=1
        return n,app
    def event(n,a,k,v,want=1):
        nonlocal count,cycles
        before=(a.memory,a._locals,a.frame)
        try:
            if k==KEY:a.key(v)
            elif k==MODE:a.switch(v)
            elif k==ACTION:a.action(v)
            else:raise AssertionError(k)
        except AppError as e:
            assert want==STATUS[e.code],(e.code,want)
            assert (a.memory,a._locals,a.frame)==before
            oracle=None
        else:assert want==1;oracle=a
        cycles+=n.event(k,v if k==MODE else a.frame.mode,0 if k==MODE else v,want,oracle);count+=1
    n,a=make(DEMO);assert a.frame.labels[1].text=='Atlas'
    event(n,a,KEY,ord('!'));assert a.frame.labels[1].text=='Atlas!'
    event(n,a,KEY,8);assert a.frame.labels[1].text=='Atlas'
    event(n,a,MODE,GUI);assert a.frame.view.text=='Atlas' and a.frame.view.caret==5
    event(n,a,KEY,ord('1'));assert a.frame.view.text=='Atlas1' and a.frame.view.caret==6
    event(n,a,ACTION,1);assert a.frame.view.text==''
    event(n,a,KEY,8);assert a.frame.view.text==''
    event(n,a,MODE,TEXT);assert a.frame.labels[1].text=='' and a.frame.labels[-1].text=='0'
    n,a=make(COPY);assert [v.text for v in a.frame.labels]==['Ab!AbA','Ab','6','65']
    event(n,a,KEY,65,6);assert a.frame.labels[0].text=='Ab!AbA'
    event(n,a,KEY,66);assert a.frame.labels[0].text=='Ab!Ab'
    event(n,a,MODE,GUI);assert [v.text for v in a.frame.labels]==['Ab!Ab','Ab']
    n,a=make(LEFT);assert a.frame.labels[0].text=='Hello'
    event(n,a,KEY,65,6);assert a.frame.labels[0].text=='Hello'
    event(n,a,KEY,66);assert a.frame.labels[0].text==''
    n,a=make(CHAR);assert a.frame.labels[0].text=='A'
    event(n,a,KEY,65);assert a.frame.labels[0].text=='A!'
    event(n,a,KEY,66,6);assert a.frame.labels[0].text=='A!'
    n,a=make(CHAR);event(n,a,KEY,32,6);assert a.frame.labels[0].text=='A'
    n,a=make(ROLLBACK);event(n,a,KEY,65,6);assert [v.text for v in a.frame.labels]==['ab','0']
    n,a=make(EDGE,GUI);assert a.frame.buttons[0].text=='x' and a.frame.view.text==''
    event(n,a,KEY,65);assert a.frame.view.text=='~'
    event(n,a,KEY,66);assert a.frame.buttons[0].text=='x~'
    n,a=make(NUMERIC_COMPAT);assert a.frame.labels[0].text=='9'
    n,a=make(SELF);assert [v.text for v in a.frame.labels]==['abab','abab','4']
    event(n,a,KEY,65);assert [v.text for v in a.frame.labels]==['a','abab','4']
    n,a=make(LONG_LABEL);event(n,a,KEY,65,6);assert a.frame.labels[0].text=='safe'
    n,a=make(MATH);assert [v.text for v in a.frame.labels]==["AD","A","67","4"]
    for src in cases()[0][10:]:
        n,a=make(src);assert a.frame.view.text=='A'
    # Dynamically too long label, invalid ASC, negative LEFT.
    for body in ('N=ASC(A$)','A$=LEFT$(A$,-1)','A$=CHR$(127)'):
        src=f'APP TEXT\nDIM A$(4)\nDIM N\nON KEY\n{body}\nENDON\nDRAW TEXT\nLABEL 0,0,A$\nENDDRAW'
        n,a=make(src);event(n,a,KEY,65,6)
    for src,want in random_cases():
        n,a=make(src);assert [v.text for v in a.frame.labels]==want
    return count,cycles

def main():
    good,bad=cases();good += [s for s,_ in random_cases()]
    js=ROOT/'Software/simulator/atlas_basic_app_compiler.js'
    node='const fs=require("fs"),c=require(process.argv[1]),a=JSON.parse(fs.readFileSync(0,"utf8")); process.stdout.write(JSON.stringify(a.map(s=>{try{return {hex:Buffer.from(c.compile(s)).toString("hex")}}catch(e){return {error:String(e.message)}}})));'
    # RED reference compiler first, then independent JS parity.
    wanted=[compile_app(s).hex() for s in good]
    result=json.loads(subprocess.check_output(['node','-e',node,str(js)],input=json.dumps(good+bad).encode()))
    for i,w in enumerate(wanted):assert result[i].get('hex')==w,(i,result[i].get('error'))
    for i,s in enumerate(bad,len(good)):
        try:compile_app(s)
        except BasicError:pass
        else:raise AssertionError(('accepted invalid source',s))
        assert result[i].get('error'),s
    n,c=run_cases(*assembled());print(f'PASS APP bounded strings {len(good)} byte-identical compiler cases, {len(bad)} invalid; {n} actual native events, {c} instructions')
if __name__=='__main__':main()

"""Strict RIGHT$/MID$ APP slices: compiler parity, native events and rollback."""
import json,random,subprocess,sys
from atlas_app import AppMachine,AppError,TEXT,GUI,BOTH,START,KEY,ACTION,MODE,decode
from test_atx3_native_event import ROOT,Native,assembled,STATUS
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app,BasicError
DEMO=(ROOT/"Software/sdk/LINEEDIT.BAS").read_text()
BIG="""APP TEXT
DIM A$(1024)
ON START
A$="a"
ENDON
ON KEY
IF EVENTVALUE()=65 THEN
 A$=A$+A$
ENDIF
IF EVENTVALUE()=66 THEN
 A$=RIGHT$(A$,1024)
ENDIF
IF EVENTVALUE()=67 THEN
 A$=MID$(A$,1025,0)
ENDIF
IF EVENTVALUE()=68 THEN
 A$=RIGHT$(A$,1025)
ENDIF
ENDON
DRAW TEXT
LABEL 0,0,LEN(A$)
ENDDRAW
"""

def program(body,setup='A$="Atlas16"\nB$="ok"',cap=16):
    return f'''APP TEXT
DIM A$(16)
DIM B$({cap})
DIM N
ON START
{setup}
ENDON
ON KEY
N=42
{body}
ENDON
DRAW TEXT
LABEL 0,0,A$
LABEL 0,1,B$
LABEL 0,2,N
ENDDRAW
'''
def cases():
    # Operations include exact/empty/exhausted source, aliases, dynamic
    # indices and nested arithmetic which shares reserved scratch locals.
    valid=[
      ('B$=RIGHT$(A$,2)', 'Atlas16','16'),
      ('B$=RIGHT$(A$,LEN(A$))','Atlas16','Atlas16'),
      ('B$=RIGHT$(A$,0)','Atlas16',''),
      ('B$=MID$(A$,2,3)','Atlas16','tla'),
      ('B$=MID$(A$,1,LEN(A$))','Atlas16','Atlas16'),
      ('B$=MID$(A$,8,0)','Atlas16',''),
      ('B$=MID$(A$,3,0)','Atlas16',''),
      ('A$=RIGHT$(A$,2)','16','ok'),
      ('A$=MID$(A$,2,4)','tlas','ok'),
      ('A$=MID$(A$,8,0)','','ok'),
      ('B$=MID$(A$,4/2,1*3)','Atlas16','tla'),
      ('B$=MID$(A$,LEN(B$),LEN(A$)/2)','Atlas16','tla'),
      ('B$=RIGHT$(A$,6/3)','Atlas16','16'),
    ]
    good=[(program(body),[x,y,'42'],1) for body,x,y in valid]
    bad=[
      'B$=RIGHT$(A$,-1)','B$=RIGHT$(A$,8)','B$=RIGHT$(A$,65535)',
      'B$=MID$(A$,0,1)','B$=MID$(A$,0,0)','B$=MID$(A$,-1,0)',
      'B$=MID$(A$,9,0)','B$=MID$(A$,7,2)','B$=MID$(A$,1,-1)',
      'B$=MID$(A$,65535,0)','B$=MID$(A$,32768,0)',
      'B$=MID$(A$,1,65535)','A$=MID$(A$,2,7)',
    ]
    good.extend((program(body),['Atlas16','ok','0'],6) for body in bad)
    good.append((program('B$=RIGHT$(A$,3)',cap=2),['Atlas16','ok','0'],6))
    good.append((program('B$=MID$(A$,1,3)',cap=2),['Atlas16','ok','0'],6))
    good.extend([(program('B$=RIGHT$(A$,0)',setup='B$="ok"'),['','','42'],1),
                 (program('B$=MID$(A$,1,0)',setup='B$="ok"'),['','','42'],1),
                 (program('B$=MID$(A$,2,0)',setup='B$="ok"'),['','ok','0'],6)])
    rng=random.Random(1627)
    for _ in range(16):
        a=''.join(rng.choice('Qabxyz012') for _ in range(rng.randrange(0,9)))
        start=rng.randrange(1,len(a)+2)
        n=rng.randrange(0,len(a)-start+2)
        good.append((program(f'B$=MID$(A$,{start},{n})',setup=f'A$="{a}"\nB$="ok"'),[a,a[start-1:start-1+n],'42'],1))
        n=rng.randrange(0,len(a)+1)
        good.append((program(f'B$=RIGHT$(A$,{n})',setup=f'A$="{a}"\nB$="ok"'),[a,a[len(a)-n:],'42'],1))
    # Existing legal variable names remain variables without parentheses.
    compat='''APP TEXT
DIM RIGHT$(4)
DIM MID$(4)
ON START
RIGHT$="OK"
MID$=RIGHT$
ENDON
DRAW TEXT
LABEL 0,0,RIGHT$
LABEL 0,1,MID$
ENDDRAW
'''
    invalid=[program(x) for x in ('B$=RIGHT$(A$)','B$=MID$(A$,1)','B$=MID$(A$,1,2,3)','B$=MID$(X$,1,2)','B$=RIGHT$("abc",2)','B$=B$+MID$(A$,1,2)','B$=B$+RIGHT$(A$,2)')]
    return good,compat,invalid

def run_cases(rom,labels,factory=Native):
    count=cycles=0
    good,compat,_=cases()
    for source,want,status in good:
        raw=compile_app(source);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
        cycles+=n.event(START,TEXT,0,1,a);count+=1
        before=(a.memory,a._locals,a.frame)
        try:a.key(65)
        except AppError as e:
            assert STATUS[e.code]==status and (a.memory,a._locals,a.frame)==before,(e.code,status)
            oracle=None
        else:assert status==1;oracle=a
        assert [x.text for x in a.frame.labels]==want,(source,want,a.frame)
        cycles+=n.event(KEY,TEXT,65,status,oracle);count+=1
    raw=compile_app(compat);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
    assert [x.text for x in a.frame.labels]==['OK','OK'];cycles+=n.event(START,TEXT,0,1,a);count+=1
    raw=compile_app(DEMO);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
    assert a.frame.view.text=="Atlas16" and a.frame.view.caret==7
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    for kind,value,mode,text,caret in (
        (KEY,256,TEXT,"Atlas16",6),(KEY,256,TEXT,"Atlas16",5),
        (KEY,88,TEXT,"AtlasX16",6),(KEY,8,TEXT,"Atlas16",5),
        (MODE,GUI,GUI,"Atlas16",5),(KEY,257,GUI,"Atlas16",6),
        (KEY,33,GUI,"Atlas1!6",7),(MODE,TEXT,TEXT,"Atlas1!6",7)):
        if kind==KEY:a.key(value)
        else:a.switch(value)
        assert a.frame.view.text==text and a.frame.view.caret==caret
        cycles+=n.event(kind,mode,0 if kind==MODE else value,1,a);count+=1
    raw=compile_app(BIG);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
    # Full 1024-word copy requires more Hack instructions than the
    # older small-fixture watchdog. The native VM budget is unchanged.
    n.run_limit=6000000
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    for length in (2,4,8,16,32,64,128,256,512,1024):
        a.key(65);assert a.frame.labels[0].text==str(length)
        cycles+=n.event(KEY,TEXT,65,1,a);count+=1
    a.key(66);assert a.frame.labels[0].text=="1024"
    cycles+=n.event(KEY,TEXT,66,1,a);count+=1
    before=(a.memory,a._locals,a.frame)
    try:a.key(68)
    except AppError as e:assert e.code=="APP_MEMORY" and (a.memory,a._locals,a.frame)==before
    else:raise AssertionError("oversized RIGHT accepted")
    cycles+=n.event(KEY,TEXT,68,6);count+=1
    a.key(67);assert a.frame.labels[0].text=="0"
    cycles+=n.event(KEY,TEXT,67,1,a);count+=1
    return count,cycles

def main():
    good,compat,invalid=cases()
    sources=[s for s,_,_ in good]+[compat,DEMO,BIG]+invalid
    js=ROOT/'Software/simulator/atlas_basic_app_compiler.js'
    node='const fs=require("fs");const compiler=require(process.argv[1]);const out=JSON.parse(fs.readFileSync(0,"utf8")).map(s=>{try{return Buffer.from(compiler.compile(s)).toString("hex")}catch(e){return null}});console.log(JSON.stringify(out));'
    got=json.loads(subprocess.check_output(['node','-e',node,str(js)],input=json.dumps(sources).encode()))
    for s,w in zip(sources,got):
        try:raw=compile_app(s)
        except BasicError:
            assert s in invalid and w is None,s
        else:assert s not in invalid and raw.hex()==w,s
    # Every older SDK26 source remains byte-identical.
    from test_atlas_browser_basic_app_compiler import cases as browser_cases
    from test_atlas_basic_app_strings import cases as string_cases,random_cases
    old,_=browser_cases();old=[s for s in old if s not in {DEMO,(ROOT/"Software/sdk/NUMFIELD.BAS").read_text(),(ROOT/"Software/sdk/MATCH.BAS").read_text(),(ROOT/"Software/sdk/GREET.BAS").read_text(),(ROOT/"Software/sdk/CYCLE.BAS").read_text(),(ROOT/"Software/sdk/CASECHK.BAS").read_text()}]
    old+=string_cases()[0]+[s for s,_ in random_cases()]
    prior=ROOT/'Software/simulator/atlas_basic_app_compiler_sdk26.js'
    oldbytes=json.loads(subprocess.check_output(['node','-e',node,str(prior)],input=json.dumps(old).encode()))
    for s,w in zip(old,oldbytes):assert compile_app(s).hex()==w,s
    print(f"PASS frozen SDK26 compiler {len(old)} old cases unchanged")
    count,cycles=run_cases(*assembled())
    print(f"PASS APP RIGHT/MID parity {len(good)+3} valid, {len(invalid)} invalid; {count} native events {cycles} instructions")
if __name__=="__main__":main()

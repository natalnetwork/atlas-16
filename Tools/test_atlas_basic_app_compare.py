"""APP lexical string conditions: compiler parity and actual native events."""
import json,random,subprocess,sys
from atlas_app import AppMachine,AppError,TEXT,GUI,BOTH,START,KEY,ACTION,MODE,decode
from test_atx3_native_event import ROOT,Native,assembled,STATUS
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app,BasicError

BIG="""APP TEXT
DIM A$(1024)
DIM N
ON START
A$="x"
ENDON
ON KEY
IF EVENTVALUE()=65 THEN
 A$=A$+A$
ENDIF
IF EVENTVALUE()=66 THEN
 IF A$=A$ THEN
  N=7
 ENDIF
ENDIF
IF EVENTVALUE()=67 THEN
 IF A$>"xxxxxxxx" THEN
  N=8
 ENDIF
ENDIF
ENDON
DRAW TEXT
LABEL 0,0,LEN(A$)
LABEL 0,1,N
ENDDRAW
"""
RELATIONS={"=":lambda a,b:a==b,"<>":lambda a,b:a!=b,"<":lambda a,b:a<b,
           "<=":lambda a,b:a<=b,">":lambda a,b:a>b,">=":lambda a,b:a>=b}
def lit(s):return '"'+s.replace('"','""')+'"'
def program(a,b,rel,left="A$",right="B$"):
    return f'''APP TEXT
DIM A$(80)
DIM B$(80)
DIM N
ON START
A$={lit(a)}
B$={lit(b)}
ENDON
ON KEY
IF {left}{rel}{right} THEN
N=1
ELSE
N=2
ENDIF
ENDON
DRAW TEXT
LABEL 0,0,N
LABEL 0,1,A$
LABEL 0,2,B$
ENDDRAW
'''
def cases():
    cases=[]
    for a,b in (("",""),("","a"),("a",""),("Atlas","Atlas"),("Atlas","Atlas16"),("Atlas16","Atlas"),("a","A"),("A","a"),('a"','a!'),('a"','a"'),("aB","aC"),("1","10")):
        for rel,fn in RELATIONS.items():
            cases.append((program(a,b,rel),["1" if fn(a,b) else "2",a,b]))
    # Literal comparisons, case sensitive ordering, escaped quotes.
    for a,b in (("yes","YES"),("",""),('a"b','a"c'),("9","10")):
        for rel,fn in RELATIONS.items():
            cases.append((program(a,b,rel,"A$",lit(b)),["1" if fn(a,b) else "2",a,b]))
            cases.append((program(a,b,rel,lit(a),"B$"),["1" if fn(a,b) else "2",a,b]))
    rng=random.Random(1629)
    for _ in range(24):
        a=''.join(rng.choice('AaQ019') for _ in range(rng.randrange(0,7)))
        b=''.join(rng.choice('AaQ019') for _ in range(rng.randrange(0,7)))
        rel=rng.choice(list(RELATIONS));cases.append((program(a,b,rel),["1" if RELATIONS[rel](a,b) else "2",a,b]))
    loop='''APP TEXT
DIM A$(8)
DIM N
ON START
A$="x"
WHILE A$<"xxxx"
A$=A$+"x"
N=N+1
WEND
ENDON
DRAW TEXT
LABEL 0,0,N
LABEL 0,1,A$
ENDDRAW
'''
    invalid=[program("a","b","=","A$","7"),program("a","b","=","A$","C$"),
             program("a","b","=","7","B$"),program("a","b","=","LEFT$(A$,1)","B$"),
             program("a","b","=","A$","B$+\"x\"")]
    return cases,loop,invalid

def run_cases(rom,labels,factory=Native):
    count=cycles=0
    good,loop,_=cases()
    for source,want in good:
        raw=compile_app(source);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
        cycles+=n.event(START,TEXT,0,1,a);count+=1
        a.key(65);assert [v.text for v in a.frame.labels]==want,(source,want,a.frame)
        cycles+=n.event(KEY,TEXT,65,1,a);count+=1
    raw=compile_app(loop);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
    assert [v.text for v in a.frame.labels]==["3","xxxx"]
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    source=(ROOT/"Software/sdk/MATCH.BAS").read_text()
    raw=compile_app(source);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
    assert a.frame.view.text=="YES" and a.frame.labels[-1].text==""
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    for kind,value,mode,text,result in (
        (KEY,10,TEXT,"YES","Accepted"),(MODE,GUI,GUI,"YES","Accepted"),
        (KEY,8,GUI,"YE","Accepted"),(KEY,115,GUI,"YEs","Accepted"),
        (ACTION,1,GUI,"YEs","Type YES"),(MODE,TEXT,TEXT,"YEs","Type YES"),
        (KEY,8,TEXT,"YE","Type YES"),(KEY,83,TEXT,"YES","Type YES"),
        (KEY,10,TEXT,"YES","Accepted")):
        if kind==KEY:a.key(value)
        elif kind==ACTION:a.action(value)
        else:a.switch(value)
        assert a.frame.view.text==text and a.frame.view.caret==len(text) and a.frame.labels[-1].text==result
        cycles+=n.event(kind,mode,0 if kind==MODE else value,1,a);count+=1
    raw=compile_app(BIG);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw);n.run_limit=6000000
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    for length in (2,4,8,16,32,64,128,256,512,1024):
        a.key(65);assert a.frame.labels[0].text==str(length)
        cycles+=n.event(KEY,TEXT,65,1,a);count+=1
    for key,result in ((66,7),(67,8)):
        a.key(key);assert a.frame.labels[1].text==str(result)
        cycles+=n.event(KEY,TEXT,key,1,a);count+=1
    return count,cycles

def main():
    good,loop,invalid=cases()
    demo=(ROOT/"Software/sdk/MATCH.BAS").read_text()
    sources=[s for s,_ in good]+[loop,demo,BIG]+invalid
    js=ROOT/'Software/simulator/atlas_basic_app_compiler.js'
    node='const fs=require("fs"),c=require(process.argv[1]);console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,"utf8")).map(s=>{try{return Buffer.from(c.compile(s)).toString("hex")}catch(e){return null}})));'
    got=json.loads(subprocess.check_output(['node','-e',node,str(js)],input=json.dumps(sources).encode()))
    for s,w in zip(sources,got):
        try:raw=compile_app(s)
        except BasicError:assert s in invalid and w is None,s
        else:assert s not in invalid and raw.hex()==w,s
    from test_atlas_browser_basic_app_compiler import cases as browser_cases
    from test_atlas_basic_app_strings import cases as string_cases,random_cases
    from test_atlas_basic_app_slices import cases as slice_cases,BIG as SLICE_BIG
    from test_atlas_basic_app_conversion import cases as conversion_cases
    old,_=browser_cases();old=[s for s in old if s not in {demo,(ROOT/"Software/sdk/GREET.BAS").read_text(),(ROOT/"Software/sdk/CYCLE.BAS").read_text(),(ROOT/"Software/sdk/CASECHK.BAS").read_text()}]
    old+=string_cases()[0]+[s for s,_ in random_cases()]
    slices,compat_old,_=slice_cases();old += [s for s,_,_ in slices]+[compat_old,SLICE_BIG]
    conv,compat_conv,_=conversion_cases();old += [s for s,_,_ in conv]+[compat_conv]
    prior=ROOT/'Software/simulator/atlas_basic_app_compiler_sdk28.js'
    oldbytes=json.loads(subprocess.check_output(['node','-e',node,str(prior)],input=json.dumps(old).encode()))
    for s,w in zip(old,oldbytes):assert compile_app(s).hex()==w,s
    print(f"PASS frozen SDK28 compiler {len(old)} old cases unchanged")
    count,cycles=run_cases(*assembled())
    print(f"PASS APP string comparison parity {len(good)+3} valid, {len(invalid)} invalid; {count} native events {cycles} instructions")
if __name__=="__main__":main()

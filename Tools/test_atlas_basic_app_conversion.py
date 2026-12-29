"""APP signed decimal conversions: Python/browser parity and native event oracle."""
import json,random,subprocess,sys
from atlas_app import AppMachine,AppError,TEXT,GUI,BOTH,START,KEY,ACTION,MODE,decode
from test_atx3_native_event import ROOT,Native,assembled,STATUS
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app,BasicError
DEMO=(ROOT/"Software/sdk/NUMFIELD.BAS").read_text()

def program(text,body,cap=16):
    lit=text.replace('"','""')
    return f'''APP TEXT
DIM A$(64)
DIM B$({cap})
DIM N
ON START
A$="{lit}"
B$="ok"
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
    good=[]
    for n in [-32768,-32767,-10000,-10,-1,0,1,9,10,99,100,999,1000,32767,65535,32768]:
        sign=n if n<32768 else n-65536
        good.append((program("x",f"B$=STR$({n})"),["x",str(sign),"42"],1))
    for txt,n in [("0",0),("-0",0),("+0",0),("00042",42),("  -12 ",-12),
                  ("+32767",32767),("-32768",-32768),(" 42",42),("42  ",42),("  +01  ",1)]:
        good.append((program(txt,"N=VAL(A$)"),[txt,"ok",str(n)],1))
    for txt in [""," ","+","-","++1","--2","1.2","1e2","1 2","1x","x1","32768","-32769","65535","+ 1","  +  "]:
        good.append((program(txt,"N=VAL(A$)"),[txt,"ok","0"],6))
    good.extend([(program(" -42 ","B$=STR$(VAL(A$)+7)"),[" -42 ","-35","42"],1),
                 (program("12","N=VAL(A$)*2+VAL(A$)/3"),["12","ok","28"],1),
                 (program("12","A$=STR$(VAL(A$)+1)"),["13","ok","42"],1),
                 (program("12","B$=B$+STR$(VAL(A$))"),["12","ok12","42"],1),
                 (program("12","B$=STR$(-32768)",cap=2),["12","ok","0"],6)])
    rng=random.Random(1628)
    for _ in range(16):
        n=rng.randrange(-32768,32768);txt=(" " if rng.randrange(2) else "")+str(n)+(" " if rng.randrange(2) else "")
        good.append((program(txt,"N=VAL(A$)\nB$=STR$(N)"),[txt,str(n),str(n)],1))
    compat='''APP TEXT
DIM VAL(2)
DIM STR$(4)
ON START
VAL(0)=7
STR$="OK"
ENDON
DRAW TEXT
LABEL 0,0,VAL(0)
LABEL 0,1,STR$
ENDDRAW
'''
    invalid=[program("12",x) for x in ("N=VAL(A$+B$)","N=VAL(X$)","N=VAL(\"12\")","B$=STR$()","B$=STR$(A$)")]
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
    assert [x.text for x in a.frame.labels]==['7','OK'];cycles+=n.event(START,TEXT,0,1,a);count+=1
    raw=compile_app(DEMO);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
    assert a.frame.view.text=="21" and a.frame.labels[-1].text==""
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    for kind,value,mode,text,result in (
        (KEY,10,TEXT,"21","42"),(MODE,GUI,GUI,"21","42"),
        (KEY,8,GUI,"2","42"),(KEY,53,GUI,"25","42"),
        (ACTION,1,GUI,"25","50"),(MODE,TEXT,TEXT,"25","50"),
        (KEY,8,TEXT,"2","50"),(KEY,8,TEXT,"","50"),
        (KEY,45,TEXT,"-","50"),(KEY,49,TEXT,"-1","50"),
        (KEY,10,TEXT,"-1","-2")):
        if kind==KEY:a.key(value)
        elif kind==ACTION:a.action(value)
        else:a.switch(value)
        assert a.frame.view.text==text and a.frame.view.caret==len(text) and a.frame.labels[-1].text==result
        cycles+=n.event(kind,mode,0 if kind==MODE else value,1,a);count+=1
    return count,cycles
def main():
    good,compat,invalid=cases()
    sources=[s for s,_,_ in good]+[compat,DEMO]+invalid
    js=ROOT/'Software/simulator/atlas_basic_app_compiler.js'
    node='const fs=require("fs"),c=require(process.argv[1]);console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,"utf8")).map(s=>{try{return Buffer.from(c.compile(s)).toString("hex")}catch(e){return null}})));'
    got=json.loads(subprocess.check_output(['node','-e',node,str(js)],input=json.dumps(sources).encode()))
    for s,w in zip(sources,got):
        try:raw=compile_app(s)
        except BasicError:assert s in invalid and w is None,s
        else:assert s not in invalid and raw.hex()==w,s
    from test_atlas_browser_basic_app_compiler import cases as browser_cases
    from test_atlas_basic_app_strings import cases as string_cases,random_cases
    from test_atlas_basic_app_slices import cases as slice_cases,BIG
    old,_=browser_cases();old=[s for s in old if s not in {DEMO,(ROOT/"Software/sdk/MATCH.BAS").read_text(),(ROOT/"Software/sdk/GREET.BAS").read_text(),(ROOT/"Software/sdk/CYCLE.BAS").read_text(),(ROOT/"Software/sdk/CASECHK.BAS").read_text()}]
    old+=string_cases()[0]+[s for s,_ in random_cases()]
    slices,compat_old,_=slice_cases();old += [s for s,_,_ in slices]+[compat_old,BIG]
    prior=ROOT/'Software/simulator/atlas_basic_app_compiler_sdk27.js'
    oldbytes=json.loads(subprocess.check_output(['node','-e',node,str(prior)],input=json.dumps(old).encode()))
    for s,w in zip(old,oldbytes):assert compile_app(s).hex()==w,s
    print(f"PASS frozen SDK27 compiler {len(old)} old cases unchanged")
    count,cycles=run_cases(*assembled())
    print(f"PASS APP STR/VAL parity {len(good)+2} valid, {len(invalid)} invalid; {count} native events {cycles} instructions")
if __name__=="__main__":main()

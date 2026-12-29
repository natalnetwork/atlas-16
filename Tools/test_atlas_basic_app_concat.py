"""APP two-atom concatenation including alias-safe suffix shifts."""
import json,random,subprocess,sys
from atlas_app import AppMachine,AppError,TEXT,GUI,BOTH,START,KEY,ACTION,MODE,decode
from test_atx3_native_event import ROOT,Native,assembled,STATUS
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app,BasicError

BIG="""APP TEXT
DIM A$(1024)
DIM B$(511)
ON START
A$="x"
ENDON
ON KEY
IF EVENTVALUE()=65 THEN
 A$=A$+A$
ENDIF
IF EVENTVALUE()=66 THEN
 B$=LEFT$(A$,511)
 A$=A$+B$
ENDIF
IF EVENTVALUE()=67 THEN
 A$="y"+A$
ENDIF
ENDON
DRAW TEXT
LABEL 0,0,LEN(A$)
LABEL 0,1,ASC(A$)
ENDDRAW
"""
def program(a,b,c,body,cap=16):
    return f'''APP TEXT
DIM A$({cap})
DIM B$(16)
DIM C$(16)
DIM N
ON START
A$="{a}"
B$="{b}"
C$="{c}"
ENDON
ON KEY
N=42
{body}
ENDON
DRAW TEXT
LABEL 0,0,A$
LABEL 0,1,B$
LABEL 0,2,C$
LABEL 0,3,N
ENDDRAW
'''
def cases():
    cases=[]
    for a,b,c in (("x","AB","yz"),("abc","def","ghi"),("","B",""),("Q","",""),("","", "")):
        for rhs,w in (("B$+C$",b+c),('B$+"!"',b+"!"),('"!"+C$',"!"+c),('"!"+A$',"!"+a),("B$+A$",b+a),('"x"+"y"',"xy"),("A$+A$",a+a),("A$+C$",a+c)):
            cases.append((program(a,b,c,"A$="+rhs),[w,b,c,"42"],1))
    # In-place right source shift, capacity equality and overflow.
    cases.extend([(program("OK","123","456","A$=B$+C$",cap=5),["OK","123","456","0"],6),
                  (program("abc","de","x","A$=B$+A$",cap=5),["deabc","de","x","42"],1),
                  (program("abc","de","x","A$=B$+A$",cap=4),["abc","de","x","0"],6),
                  (program("abc","de","x",'A$="!"+A$',cap=3),["abc","de","x","0"],6)])
    rng=random.Random(1630)
    for _ in range(24):
        a,b,c=[''.join(rng.choice('Qab123') for _ in range(rng.randrange(0,7))) for i in range(3)]
        cases.append((program(a,b,c,"A$=B$+A$"),[b+a,b,c,"42"],1))
    invalid=[program("a","b","c","A$=B$+C$+A$"),program("a","b","c","A$=B$+CHR$(65)"),program("a","b","c","A$=X$+A$"),program("a","b","c","A$=B$+2")]
    return cases,invalid
def run_cases(rom,labels,factory=Native):
    count=cycles=0
    good,_=cases()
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
    source=(ROOT/"Software/sdk/GREET.BAS").read_text()
    raw=compile_app(source);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
    assert a.frame.view.text=="Atlas" and a.frame.labels[-1].text=="Hello, Atlas!"
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    for kind,value,mode,text,result in (
        (KEY,88,TEXT,"AtlasX","Hello, AtlasX!"),(KEY,8,TEXT,"Atlas","Hello, Atlas!"),
        (MODE,GUI,GUI,"Atlas","Hello, Atlas!"),(KEY,33,GUI,"Atlas!","Hello, Atlas!!"),
        (ACTION,1,GUI,"","Hello, !"),(MODE,TEXT,TEXT,"","Hello, !")):
        if kind==KEY:a.key(value)
        elif kind==ACTION:a.action(value)
        else:a.switch(value)
        assert a.frame.view.text==text and a.frame.view.caret==len(text) and a.frame.labels[-1].text==result
        cycles+=n.event(kind,mode,0 if kind==MODE else value,1,a);count+=1
    raw=compile_app(BIG);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw);n.run_limit=6000000
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    for length in (2,4,8,16,32,64,128,256,512):
        a.key(65);assert a.frame.labels[0].text==str(length)
        cycles+=n.event(KEY,TEXT,65,1,a);count+=1
    a.key(66);assert a.frame.labels[0].text=="1023"
    cycles+=n.event(KEY,TEXT,66,1,a);count+=1
    a.key(67);assert [v.text for v in a.frame.labels]==["1024","121"]
    cycles+=n.event(KEY,TEXT,67,1,a);count+=1
    before=(a.memory,a._locals,a.frame)
    try:a.key(67)
    except AppError as e:assert e.code=="APP_MEMORY" and (a.memory,a._locals,a.frame)==before
    else:raise AssertionError("overflow prepend accepted")
    cycles+=n.event(KEY,TEXT,67,6);count+=1
    return count,cycles
def main():
    good,invalid=cases()
    demo=(ROOT/"Software/sdk/GREET.BAS").read_text()
    sources=[s for s,_,_ in good]+[demo,BIG]+invalid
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
    from test_atlas_basic_app_compare import cases as compare_cases,BIG as COMPARE_BIG
    old,_=browser_cases();old=[s for s in old if s not in {demo,(ROOT/"Software/sdk/CYCLE.BAS").read_text(),(ROOT/"Software/sdk/CASECHK.BAS").read_text()}]
    old+=string_cases()[0]+[s for s,_ in random_cases()]
    slices,compat_old,_=slice_cases();old += [s for s,_,_ in slices]+[compat_old,SLICE_BIG]
    conv,compat_conv,_=conversion_cases();old += [s for s,_,_ in conv]+[compat_conv]
    comp,loop,_=compare_cases();old += [s for s,_ in comp]+[loop,COMPARE_BIG]
    prior=ROOT/'Software/simulator/atlas_basic_app_compiler_sdk29.js'
    oldbytes=json.loads(subprocess.check_output(['node','-e',node,str(prior)],input=json.dumps(old).encode()))
    for s,w in zip(old,oldbytes):assert compile_app(s).hex()==w,s
    print(f"PASS frozen SDK29 compiler {len(old)} old cases unchanged")
    count,cycles=run_cases(*assembled())
    print(f"PASS APP two-atom concat parity {len(good)+2} valid, {len(invalid)} invalid; {count} native events {cycles} instructions")
if __name__=="__main__":main()

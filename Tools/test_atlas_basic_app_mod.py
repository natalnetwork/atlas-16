"""APP signed remainder, operator precedence, rollback and old compiler parity."""
import json, random, subprocess, sys
from atlas_app import AppMachine, AppError, TEXT, GUI, START, KEY, ACTION, MODE
from test_atx3_native_event import ROOT, Native, assembled, STATUS
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app, BasicError

def signed(n):return (n+32768)%65536-32768

def remainder(a,b):
    a,b=signed(a),signed(b)
    r=abs(a)%abs(b)
    return -r if a<0 else r

def program(expr):
    return f'''APP TEXT
DIM N
DIM X
ON START
N=7
X=19
ENDON
ON KEY
X=42
N={expr}
ENDON
DRAW TEXT
LABEL 0,0,N
LABEL 0,1,X
ENDDRAW
'''

def cases():
    pairs=[(a,b) for a in (-32768,-32767,-7,-1,0,1,7,32767,65535) for b in (-32768,-7,-1,1,3,32767)]
    rng=random.Random(1631)
    pairs += [(rng.randrange(-32768,32768),rng.choice([i for i in range(-65,66) if i])) for _ in range(25)]
    good=[(program(f'{a} MOD {b}'),[str(remainder(a,b)), '42'],1) for a,b in pairs]
    for expr,answer in [('10 MOD 4*3',6),('10 MOD (4*3)',10),('20/3 MOD 4',2),('20 MOD 3/2',1),('1+10 MOD 4*3',7),('10 MOD 4+3',5),('(-32768 MOD -1)',0),('65535 MOD 3',-1),('(-7 MOD 3) AND 1',1),('20 MOD (11 MOD 4)',2),('(20 MOD 3)*(9/2)',8),('100/((20 MOD 3)+3)',20),('N MOD X',7)]:
        good.append((program(expr),[str(answer),'42'],1))
    good += [(program('X MOD 0'),['7','19'],6),(program('X MOD (N-N)'),['7','19'],6),(program('7 MOD (1 MOD 1)'),['7','19'],6)]
    # preserve MOD as a legal identifier in factor position (contextual keyword).
    contextual=program('MOD MOD 3').replace('DIM N','DIM MOD\nDIM N').replace('N=7','MOD=11\nN=7')
    good.append((contextual,['2','42'],1))
    invalid=[program('7 MOD'),program('MOD 3'),program('7 MOD "x"'),program('7 MOD MOD')]
    return good,invalid

def run_cases(rom,labels,factory=Native):
    count=cycles=0
    for source,want,status in cases()[0]:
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
    source=(ROOT/'Software/sdk/CYCLE.BAS').read_text();raw=compile_app(source);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
    assert a.frame.labels[-1].text=='58'
    cycles+=n.event(START,TEXT,0,1,a);count+=1
    for kind,value,mode,want in [(KEY,43,TEXT,'59'),(MODE,GUI,GUI,'59'),(ACTION,1,GUI,'0'),(ACTION,1,GUI,'1'),(MODE,TEXT,TEXT,'1')]:
        if kind==KEY:a.key(value)
        elif kind==ACTION:a.action(value)
        else:a.switch(value)
        assert a.frame.labels[-1].text==want
        cycles+=n.event(kind,mode,0 if kind==MODE else value,1,a);count+=1
    return count,cycles

def old_sources():
    from test_atlas_browser_basic_app_compiler import cases as browser_cases
    from test_atlas_basic_app_strings import cases as string_cases,random_cases
    from test_atlas_basic_app_slices import cases as slice_cases,BIG as SLICE_BIG
    from test_atlas_basic_app_conversion import cases as conversion_cases
    from test_atlas_basic_app_compare import cases as compare_cases,BIG as COMPARE_BIG
    from test_atlas_basic_app_concat import cases as concat_cases,BIG as CONCAT_BIG
    old,_=browser_cases();old=[s for s in old if s not in {(ROOT/"Software/sdk/CYCLE.BAS").read_text(),(ROOT/"Software/sdk/CASECHK.BAS").read_text()}];old+=string_cases()[0]+[s for s,_ in random_cases()]
    slices,compat_old,_=slice_cases();old += [s for s,_,_ in slices]+[compat_old,SLICE_BIG]
    conv,compat_conv,_=conversion_cases();old += [s for s,_,_ in conv]+[compat_conv]
    comp,loop,_=compare_cases();old += [s for s,_ in comp]+[loop,COMPARE_BIG]
    old += [s for s,_,_ in concat_cases()[0]]+[CONCAT_BIG,(ROOT/'Software/sdk/GREET.BAS').read_text()]
    old += [program('MOD+1').replace('DIM N','DIM MOD\nDIM N').replace('N=7','MOD=11\nN=7')]
    return old

def main():
    good,invalid=cases();demo=(ROOT/'Software/sdk/CYCLE.BAS').read_text()
    sources=[s for s,_,_ in good]+[demo]+invalid
    js=ROOT/'Software/simulator/atlas_basic_app_compiler.js'
    node='const fs=require("fs"),c=require(process.argv[1]);console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,"utf8")).map(s=>{try{return Buffer.from(c.compile(s)).toString("hex")}catch(e){return null}})));'
    got=json.loads(subprocess.check_output(['node','-e',node,str(js)],input=json.dumps(sources).encode()))
    for s,w in zip(sources,got):
        try:raw=compile_app(s)
        except BasicError:assert s in invalid and w is None,s
        else:assert s not in invalid and raw.hex()==w,s
    old=old_sources();prior=ROOT/'Software/simulator/atlas_basic_app_compiler_sdk30.js'
    oldbytes=json.loads(subprocess.check_output(['node','-e',node,str(prior)],input=json.dumps(old).encode()))
    for s,w in zip(old,oldbytes):assert compile_app(s).hex()==w,s
    print(f'PASS frozen SDK30 compiler {len(old)} old cases unchanged')
    count,cycles=run_cases(*assembled())
    print(f'PASS APP MOD parity {len(good)+1} valid, {len(invalid)} invalid; {count} native events {cycles} instructions')
if __name__=='__main__':main()

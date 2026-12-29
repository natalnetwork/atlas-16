"""ASCII case conversion in native ATX3; exact source/destination and rollback."""
import json,random,subprocess,sys
from atlas_app import AppMachine,AppError,TEXT,GUI,START,KEY,ACTION,MODE
from test_atx3_native_event import ROOT,Native,assembled,STATUS
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app,BasicError

def lit(s):return '"'+s.replace('"','""')+'"'
def program(a,b,expr,cap=100):
    return f'''APP TEXT
DIM A$({cap})
DIM B$(100)
DIM X
ON START
A$={lit(a)}
B$={lit(b)}
ENDON
ON KEY
X=42
A$={expr}
ENDON
DRAW TEXT
LABEL 0,0,LEN(A$)
LABEL 0,1,X
ENDDRAW
'''
BIG='''APP TEXT
DIM A$(1024)
ON START
A$="a"
ENDON
ON KEY
IF EVENTVALUE()=65 THEN
 A$=A$+A$
ENDIF
IF EVENTVALUE()=66 THEN
 A$=UCASE$(A$)
ENDIF
IF EVENTVALUE()=67 THEN
 A$=LCASE$(A$)
ENDIF
ENDON
DRAW TEXT
LABEL 0,0,LEN(A$)
LABEL 0,1,ASC(A$)
ENDDRAW
'''
def cases():
    good=[]
    for a,b in [('AbC','zYx'),('',''),('AZaz09 "!','ABC!?'),('good',' '.join(['z','a','A','Z'])),('abc',''.join(chr(i) for i in range(32,127)))]:
        for f,fn in [('UCASE$',str.upper),('LCASE$',str.lower)]:
            good += [(program(a,b,f+'(A$)'),fn(a),b,1),(program(a,b,f+'(B$)'),fn(b),b,1),(program(a,b,f+'('+lit(a)+')'),fn(a),b,1)]
    rng=random.Random(1632)
    for _ in range(30):
        a=''.join(rng.choice('AZaz 09!?') for _ in range(rng.randrange(0,30)))
        b=''.join(rng.choice('AbZa 012s') for _ in range(rng.randrange(0,30)))
        good.extend([(program(a,b,'UCASE$(A$)'),a.upper(),b,1),(program(a,b,'LCASE$(B$)'),b.lower(),b,1)])
    good.extend([(program('old','ABCDE','UCASE$(B$)',cap=4),'old','ABCDE',6),(program('old','ABCd','LCASE$(B$)',cap=4),'abcd','ABCd',1)])
    invalid=[program('a','b','UCASE$(Z$)'),program('a','b','A$+UCASE$(B$)'),program('a','b','UCASE$(LCASE$(B$))'),program('a','b','LCASE$(7)'),program('a','b','UCASE$(A$)+B$')]
    return good,invalid

def run_cases(rom,labels,factory=Native):
    ncases=cycles=0
    for source,want,other,status in cases()[0]:
        raw=compile_app(source);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
        cycles+=n.event(START,TEXT,0,1,a);ncases+=1
        before=(a.memory,a._locals,a.frame)
        # Formatter words 0..5 reserved; find the two declared private spans
        # from output oracle and original declaration order in APP data.
        try:a.key(65)
        except AppError as e:
            assert STATUS[e.code]==status and (a.memory,a._locals,a.frame)==before;oracle=None
        else:assert status==1;oracle=a
        assert [x.text for x in a.frame.labels]==[str(len(want)),str(42 if status==1 else 0)]
        # Use the actual memory state as the content check; declarations are
        # contiguous in memory (formatter scratch, then A and B).
        cap=int(source.split('DIM A$(')[1].split(')')[0]);m=a.memory
        assert m[6]==len(want) and ''.join(map(chr,m[7:7+len(want)]))==want,(source,want,m[:20])
        bbase=7+cap;assert m[bbase]==len(other) and ''.join(map(chr,m[bbase+1:bbase+1+len(other)]))==other
        cycles+=n.event(KEY,TEXT,65,status,oracle);ncases+=1
    source=(ROOT/'Software/sdk/CASECHK.BAS').read_text();raw=compile_app(source);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw)
    cycles+=n.event(START,TEXT,0,1,a);ncases+=1
    for kind,value,mode,text,result in ((KEY,10,TEXT,'yes','Accepted'),(MODE,GUI,GUI,'yes','Accepted'),(KEY,8,GUI,'ye','Accepted'),(KEY,83,GUI,'yeS','Accepted'),(ACTION,1,GUI,'yeS','Accepted'),(KEY,88,GUI,'yeSX','Accepted'),(ACTION,1,GUI,'yeSX','Type YES'),(MODE,TEXT,TEXT,'yeSX','Type YES')):
        if kind==KEY:a.key(value)
        elif kind==ACTION:a.action(value)
        else:a.switch(value)
        assert a.frame.view.text==text and a.frame.labels[-1].text==result
        cycles+=n.event(kind,mode,0 if kind==MODE else value,1,a);ncases+=1
    raw=compile_app(BIG);a=AppMachine(raw,TEXT);n=factory(rom,labels,raw);n.run_limit=6000000
    cycles+=n.event(START,TEXT,0,1,a);ncases+=1
    for length in (2,4,8,16,32,64,128,256,512,1024):
        a.key(65);assert a.frame.labels[0].text==str(length)
        cycles+=n.event(KEY,TEXT,65,1,a);ncases+=1
    a.key(66);assert [v.text for v in a.frame.labels]==['1024','65'];assert a.memory[7:1031]==tuple([65]*1024)
    cycles+=n.event(KEY,TEXT,66,1,a);ncases+=1
    a.key(67);assert [v.text for v in a.frame.labels]==['1024','97'];assert a.memory[7:1031]==tuple([97]*1024)
    cycles+=n.event(KEY,TEXT,67,1,a);ncases+=1
    return ncases,cycles

def main():
    good,invalid=cases();demo=(ROOT/'Software/sdk/CASECHK.BAS').read_text()
    sources=[s for s,*_ in good]+[demo,BIG]+invalid
    js=ROOT/'Software/simulator/atlas_basic_app_compiler.js'
    node='const fs=require("fs"),c=require(process.argv[1]);console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,"utf8")).map(s=>{try{return Buffer.from(c.compile(s)).toString("hex")}catch(e){return null}})));'
    got=json.loads(subprocess.check_output(['node','-e',node,str(js)],input=json.dumps(sources).encode()))
    for s,w in zip(sources,got):
        try:raw=compile_app(s)
        except BasicError:assert s in invalid and w is None,s
        else:assert s not in invalid and raw.hex()==w,s
    from test_atlas_basic_app_mod import old_sources,cases as mod_cases
    old=[s for s in old_sources() if s!=demo]+[s for s,_,_ in mod_cases()[0]]+[(ROOT/'Software/sdk/CYCLE.BAS').read_text()]
    old += [program('a','b','UCASE$').replace('DIM B$(100)','DIM B$(100)\nDIM UCASE$(4)').replace('B$="b"','B$="b"\nUCASE$="Ab"')]
    prior=ROOT/'Software/simulator/atlas_basic_app_compiler_sdk31.js'
    oldbytes=json.loads(subprocess.check_output(['node','-e',node,str(prior)],input=json.dumps(old).encode()))
    for s,w in zip(old,oldbytes):assert compile_app(s).hex()==w,s
    print(f'PASS frozen SDK31 compiler {len(old)} old cases unchanged')
    count,cycles=run_cases(*assembled())
    print(f'PASS APP ASCII case parity {len(good)+2} valid, {len(invalid)} invalid; {count} native events {cycles} instructions')
if __name__=='__main__':main()

"""Browser-host BASIC APP compiler parity with the established Python emitter."""
import argparse,json,random,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/sdk"))
from atlas_basic_app import compile_app
from atlas_basic import BasicError

def cases():
    sources=[]
    for p in (ROOT/"Software/sdk").glob("*.BAS"):
        s=p.read_text()
        if p.name!="APPBAD.BAS" and any(line.upper().startswith("APP ") for line in s.splitlines()):
            sources.append(s)
    sources.extend([
        'APP TEXT\nDRAW TEXT\nLABEL 0,1,"Hello ""Atlas"""\nENDDRAW',
        'APP GUI\nDRAW GUI\nBUTTON 10,20,60,30,1,"OK"\nLABEL 10,60,32768\nENDDRAW',
        'APP BOTH\nDIM X\nDIM A(8)\nON START\nX=-3\nA(2)=42\nENDON\nDRAW TEXT\nLABEL 1,1,A(2)\nLABELU 1,2,X\nENDDRAW\nDRAW GUI\nLABEL 1,1,A(2)\nENDDRAW',
        'APP TEXT\nDIM A(4)\nON START\nA(0)=65\nA(1)=66\nENDON\nDRAW TEXT\nLABELBUF 1,1,A,2\nTEXTVIEW 1,3,20,4,A,2,0\nENDDRAW',
        'APP TEXT\nDIM I\nDIM N\nON START\nFOR I=1 TO 5\nN=N+I\nNEXT I\nWHILE N>10\nN=N-1\nWEND\nENDON\nDRAW TEXT\nLABEL 0,0,N\nENDDRAW',
        'APP TEXT\nDIM X\nON START\nX=7/2\nENDON\nDRAW TEXT\nLABEL 1,1,X\nLABEL 1,2,9/3\nENDDRAW',
    ])
    rng=random.Random(1624)
    for i in range(72):
        x=rng.randint(0,32000);y=rng.randint(1,100);op=rng.choice(['+','-','*','/','AND','OR','XOR'])
        sources.append(f'APP TEXT\nDIM A\nON START\nA=({x} {op} {y})\nENDON\nDRAW TEXT\nLABEL 1,1,A\nENDDRAW')
    for i in range(60):
        start=rng.randint(-8,8);bound=rng.randint(-8,8);step=rng.choice([-3,-2,-1,1,2,3])
        rel=rng.choice(["=","<>","<","<=",">",">="])
        sources.append(f'APP BOTH\nDIM I\nDIM X\nDIM A(8)\nON START\nFOR I={start} TO {bound} STEP {step}\nX=X+I\nNEXT I\nIF X {rel} 2 THEN\nA(3)=42\nELSE\nA(3)=7\nENDIF\nENDON\nON KEY\nIF EVENTVALUE()=43 THEN\nX=X+1\nENDIF\nENDON\nDRAW TEXT\nLABEL 1,1,X\nLABEL 1,2,A(3)\nENDDRAW\nDRAW GUI\nBUTTON 12,20,80,25,1,"+"\nLABEL 12,60,X\nENDDRAW')
    for v in [0,1,32767,32768,65535]:
        sources.append(f'APP TEXT\nDRAW TEXT\nLABEL 1,1,{v}\nLABELU 1,2,{v}\nENDDRAW')
    bad=[
        (ROOT/"Software/sdk/APPBAD.BAS").read_text(),
        '', 'APP MAYBE','APP BOTH\nDRAW TEXT\nENDDRAW','APP TEXT\nDRAW GUI\nENDDRAW',
        'APP TEXT\nDIM X\nDIM X\nDRAW TEXT\nENDDRAW',
        'APP TEXT\nDRAW TEXT\nLABEL 1,1,"a"\nLABEL 1,1,1/\nENDDRAW',
        'APP TEXT\nDRAW TEXT\nBUTTON 1,1,4,4,1,"bad"\nENDDRAW',
        'APP TEXT\nON ACTION\nENDON\nDRAW TEXT\nENDDRAW',
        'APP TEXT\nDRAW TEXT\nLABEL 1,1,UNDECLARED\nENDDRAW',
        'APP TEXT\nDRAW TEXT\nLABEL 1,1,"é"\nENDDRAW',
        'APP TEXT\nDIM X\nON START\nIF X=1 THEN\nX=2\nENDON\nDRAW TEXT\nENDDRAW',
        'APP TEXT\nDIM X\nON START\nFOR X=1 TO 2\nNEXT Y\nENDON\nDRAW TEXT\nENDDRAW',
        'APP TEXT\nDIM ARR(0)\nDRAW TEXT\nENDDRAW',
        'APP TEXT\nDRAW TEXT\nLABEL 1,1,"'+'x'*81+'"\nENDDRAW',
        'APP TEXT\nDRAW TEXT\nLABEL 1,1,65536\nENDDRAW',
        'APP TEXT\nDRAW TEXT\nLABEL 1,1,1;eval("x")\nENDDRAW',
        'APP TEXT\nDRAW TEXT\nENDDRAW\nDRAW TEXT\nENDDRAW',
    ]
    for s in sources:
        compile_app(s) # ensure test reference accepts
    for s in bad:
        try:compile_app(s)
        except BasicError:continue
        raise AssertionError(("bad input accepted by reference",s))
    return sources,bad

def main():
    a=argparse.ArgumentParser();a.add_argument("--node",default="node");x=a.parse_args()
    good,bad=cases()
    js=ROOT/"Software/simulator/atlas_basic_app_compiler.js"
    node='const fs=require("fs"),c=require(process.argv[1]),a=JSON.parse(fs.readFileSync(0,"utf8")); process.stdout.write(JSON.stringify(a.map(s=>{try{return {hex:Buffer.from(c.compile(s)).toString("hex")}}catch(e){return {error:String(e.message)}}})));'
    result=json.loads(subprocess.check_output([x.node,"-e",node,str(js)],input=json.dumps(good+bad).encode()))
    for i,s in enumerate(good):
        want=compile_app(s)
        assert result[i].get("hex")==want.hex(),(i,s,result[i].get("error"),result[i].get("hex","")[:100],want.hex()[:100])
    for i,s in enumerate(bad,len(good)):assert result[i].get("error"),(i,s)
    # All pre-SDK25 programs retain exactly the frozen SDK24 bytecode.
    legacy=ROOT/"Software/simulator/atlas_basic_app_compiler_sdk24.js"
    prior=[s for s in good if s not in {(ROOT/"Software/sdk/TEXTIN.BAS").read_text(),(ROOT/"Software/sdk/LINEEDIT.BAS").read_text(),(ROOT/"Software/sdk/NUMFIELD.BAS").read_text(),(ROOT/"Software/sdk/MATCH.BAS").read_text(),(ROOT/"Software/sdk/GREET.BAS").read_text(),(ROOT/"Software/sdk/CYCLE.BAS").read_text(),(ROOT/"Software/sdk/CASECHK.BAS").read_text()}]
    old=json.loads(subprocess.check_output([x.node,"-e",node,str(legacy)],input=json.dumps(prior).encode()))
    for i,s in enumerate(prior):assert old[i].get("hex")==compile_app(s).hex(),(i,s)
    print(f"PASS unchanged frozen SDK24 APP compiler: {len(prior)} byte-identical legacy programs")
    print(f"PASS browser-host Atlas BASIC APP: {len(good)} byte-identical Python reference programs, {len(bad)} invalid source cases")
if __name__=="__main__":main()

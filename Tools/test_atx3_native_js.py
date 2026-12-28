"""Cross-check a real Hack instruction browser simulator and ATX3 guest ROM."""
from pathlib import Path
import json,random,subprocess,tempfile
from dataclasses import asdict
from atlas_app import AppMachine,AppError,TEXT,GUI,BOTH
from atlas_edit_app import editor_image
from test_atx3_native_event import ROOT,assembled
def main():
    rng=random.Random(1623);cases=[]
    for flags in (TEXT,GUI,BOTH):
        raw=editor_image(flags);mode=TEXT if flags&TEXT else GUI
        app=AppMachine(raw,mode);events=[];expected=[]
        for i in range(600):
            op,value=rng.choice([("key",rng.choice([8,10,256,257,258,259,260,261,262]+list(range(32,127)))),("switch",rng.choice([TEXT,GUI])),("action",rng.choice([1,2,99]))])
            events.append((op,value));error=None
            try:getattr(app,op)(value)
            except AppError as e:error=e.code
            expected.append({"error":error,"frame":asdict(app.frame),"memory":list(app.memory)})
        cases.append({"image":raw.hex(),"mode":mode,"events":events,"expected":expected})
    rom,labels=assembled()
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"oracle.json";p.write_text(json.dumps(dict(cases=cases,rom=rom,load=labels["ATX3_LOAD"],event=labels["ATX3_EVENT"],ret=labels["RETURN"])))
        script=r'''
const fs=require("fs"),assert=require("assert");
const {AppMachine,configure}=require(process.argv[1]);
const data=JSON.parse(fs.readFileSync(process.argv[2],"utf-8"));configure(data);
let n=0,steps=0;
for(const c of data.cases){const app=new AppMachine(Uint8Array.from(Buffer.from(c.image,"hex")),c.mode);
 for(let i=0;i<c.events.length;i++){const [op,val]=c.events[i];let error=null;
  try{app[op](val)}catch(e){error=e.code}
  assert.deepStrictEqual({error,frame:app.frame,memory:app.memory},c.expected[i]);n++;
 }
 steps+=app.instructions;
}
console.log("PASS "+n+" native-ROM browser events, "+steps+" actual Hack instructions, exact oracle frame/errors/memory");
'''
        subprocess.run(["node","-e",script,str(ROOT/"Software/apps/atlas_app_native.js"),str(p)],check=True)
if __name__=="__main__":main()

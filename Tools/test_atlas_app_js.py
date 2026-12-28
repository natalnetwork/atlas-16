#!/usr/bin/env python3
"""Compare host/JS ATX3 VMs using entire immutable frame and memory."""
import json,random,subprocess,tempfile
from dataclasses import asdict
from pathlib import Path
from atlas_app import AppMachine,AppError,TEXT,GUI,BOTH
from atlas_edit_app import editor_image
ROOT=Path(__file__).resolve().parents[1]
def main():
    rng=random.Random(1623)
    all_cases=[]
    for flags in (TEXT,GUI,BOTH):
        raw=editor_image(flags);app=AppMachine(raw,TEXT if flags&TEXT else GUI)
        events=[];expected=[]
        for i in range(600):
            op,value=rng.choice([("key",rng.choice([8,10,256,257,258,259,260,261,262]+list(range(32,127)))),("switch",rng.choice([TEXT,GUI])),("action",rng.choice([1,2,99]))])
            events.append((op,value))
            error=None
            try:getattr(app,op)(value)
            except AppError as e:error=e.code
            expected.append({"error":error,"frame":asdict(app.frame),"memory":list(app.memory)})
        all_cases.append({"image":raw.hex(),"mode":TEXT if flags&TEXT else GUI,"events":events,"expected":expected})
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"oracle.json";p.write_text(json.dumps(all_cases))
        script=r'''
const fs=require("fs"),assert=require("assert");
const {AppMachine}=require(process.argv[1]);
const cases=JSON.parse(fs.readFileSync(process.argv[2],"utf-8"));let n=0;
for(const c of cases){const app=new AppMachine(Uint8Array.from(Buffer.from(c.image,"hex")),c.mode);
 for(let i=0;i<c.events.length;i++){const [op,val]=c.events[i];let error=null;
  try{app[op](val)}catch(e){error=e.code}
  assert.deepStrictEqual({error,frame:app.frame,memory:app.memory},c.expected[i]);n++;
 }
}
console.log("PASS "+n+" Python/JS ATX3 events, exact frame, error and full private memory");
'''
        subprocess.run(["node","-e",script,str(ROOT/"Software/apps/atlas_app_reference.js"),str(p)],check=True)
if __name__=="__main__":main()

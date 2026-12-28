"""Transactional editor Enter versus the independent language planner.
Smart editor variant uses an opt-in, read-only event plan service.
"""
import json,subprocess
from pathlib import Path
from atlas_app import AppMachine,TEXT,GUI
from atlas_edit_app import editor_image
ROOT=Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/"Software/apps/atlas_edit_languages.json").read_text())
SCRIPT="""const fs=require('fs');const L=require(process.argv[1]);const input=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(input.cases.map(x=>L.indentPlan(x[1],x[2],L.detect(L.validate(input.setup),x[0])))));"""
CASES=[
 ("a.bas","IF 1 THEN",9),
 ("a.bas","IF 1 THEN\n  PRINT 1\n    ELSE",24),
 ("a.bas","IF 1 THEN\n  PRINT 1\n    ENDIF",25),
 ("a.bas","IF 1 THEN REM X",15),
 ("a.bas","PRINT \"IF THEN\"",15),
 ("a.bas","IF 1 THEN extra",9),
 ("a.py","if n:",5),
 ("a.py","if n:\n    print(n)\n    else:",25),
 ("a.py","a = \"if:\"",10),
 ("a.c","int main(){",11),
 ("a.c","int main(){\n  x=1;\n    }",22),
 ("a.c",'printf("{");',12),
 ("a.asm","  D=M",5),
 ("a.txt","  hello world",8),
 ("a.txt","X"*1023,500),
 ("a.txt","X"*1024,100),
 ("a.bas"," "*260+"ENDIF",265),
]
# Use exact source length for intended end-of-line probes.
CASES=[(f,s,len(s) if (f,s) not in [("a.bas","IF 1 THEN extra"),("a.txt","  hello world"),("a.txt","X"*1023),("a.txt","X"*1024)] else c) for f,s,c in CASES]
def expected(s,caret,p):
    delta=p["targetIndent"]-p["oldIndent"] if p["atEnd"] else 0
    if len(s)+delta+1+p["nextIndent"]>1024:
        return (s[:caret]+"\n"+s[caret:],caret+1) if len(s)<1024 else (s,caret)
    if p["atEnd"]:
        i=p["start"];old=p["oldIndent"];target=p["targetIndent"]
        s=s[:i]+" "*target+s[i+old:];caret+=delta
    ins="\n"+" "*p["nextIndent"]
    return s[:caret]+ins+s[caret:],caret+len(ins)
def main():
    plans=json.loads(subprocess.check_output(["node","-e",SCRIPT,str(ROOT/"Software/apps/atlas_edit_languages.js")],input=json.dumps({"setup":CONFIG,"cases":CASES}).encode()))
    app=AppMachine(editor_image(smart=True),TEXT,editor_services=True)
    cases=0
    for (f,s,caret),p in zip(CASES,plans):
        # Real ATX3 key events build the document; do not mock mutation.
        app=AppMachine(editor_image(smart=True),TEXT,editor_services=True)
        for ch in s:app.key(ord(ch))
        for _ in range(len(s)-caret):app.key(256)
        if cases%2:app.switch(GUI)
        app.key_with_indent(p)
        want=expected(s,caret,p)
        assert (app.frame.view.text,app.frame.view.caret)==want,(f,s[:30],caret,p,app.frame.view.text[:50],want[0][:50])
        cases+=1
    print(f"PASS smart editor transaction {cases} independent planner cases, both modes")
if __name__=="__main__":main()

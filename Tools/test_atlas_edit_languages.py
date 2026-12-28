"""Portable configurable language lexer and indentation, host staging tests."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
def main():
    script=r'''
const assert=require("assert"),fs=require("fs");
const lang=require(process.argv[1]);
const setup=lang.validate(JSON.parse(fs.readFileSync(process.argv[2],"utf-8")));
for(const [file,id] of [["HELLO.BAS","basic"],["m.PY","python"],["x.c","c"],["x.H","c"],["x.jack","jack"],["x.ASM","hack"],["file.txt","plain"]])
 assert.equal(lang.detect(setup,file).id,id);
function lex(id,text){const p=setup.languages.find(x=>x.id===id);return lang.lex(text,p);}
function kind(id,text,needle){const a=text.indexOf(needle);assert(a>=0);return lex(id,text)[a];}
assert.equal(kind("basic",'if X THEN',"if"),"keyword");
assert.equal(kind("basic",'REM IF X THEN',"IF"),"comment");
assert.equal(kind("basic",'LABEL 0,0,"IF ""THEN"""',"IF"),"string");
assert.equal(kind("basic",'LABEL 0,0,EVENTVALUE()',"EVENTVALUE"),"builtin");
assert.equal(kind("python",'if x: # while',"while"),"comment");
assert.equal(kind("python",'print("# comment")',"#"),"string");
assert.equal(kind("python",'"""if\nwhile"""\nprint(0)',"while"),"string");
assert.equal(kind("c",'/* while\nif */\nint x=0xFFU;', "if"),"comment");
assert.equal(kind("c",'const char *s = "//";',"//"),"string");
assert.equal(kind("c",'int x=0xFFU;', "0xFFU"),"number");
assert.equal(kind("jack",'let x=TRUE;',"let"),"keyword");
assert.equal(kind("hack",'@R0 // D=M',"R0"),"constant");
assert.equal(kind("hack",'D;JNE',"JNE"),"keyword");
function plan(id,txt){return lang.indentPlan(txt,txt.length,setup.languages.find(x=>x.id===id));}
for(const [id,txt,current,next] of [
 ["basic","APP BOTH\nDRAW TEXT",0,2],
 ["basic","APP BOTH\nDRAW TEXT\n  IF X THEN",2,4],
 ["basic","APP BOTH\nDRAW TEXT\n  IF X THEN\n    LABEL 1,1,\"ENDIF\"\n    ELSE",2,4],
 ["basic","DRAW TEXT\n  FOR I=0 TO 7\n    LABEL 0,0,I\n    NEXT I",2,2],
 ["basic","DRAW TEXT\n  REM IF X THEN",2,2],
 ["basic","DRAW TEXT\n  ENDDRAW",0,0],
 ["python","if x:",0,4],
 ["python","if x:\n    print(x)\n    else:",0,4],
 ["python","if x:\n    print(x)\nelse:",0,4],
 ["python","print(\"if x:\") # x:",0,0],
 ["c","int main() {",0,4],
 ["c","int main() {\n    if(x){\n        } else {",4,8],
 ["c","int main() {\n    /* } */",4,4],
 ["jack","class Main {\n    function int main() {",4,8],
 ["hack","    D=M",4,4]
]){
 const r=plan(id,txt);assert.deepEqual([r.targetIndent,r.nextIndent],[current,next],[id,txt,r]);
}
const first=lang.indentPlan("\nIF X THEN",0,setup.languages.find(x=>x.id==="basic"));
assert.equal(first.start,0);
assert.deepEqual([plan("basic","IF X NOTTHEN").targetIndent,plan("basic","IF X NOTTHEN").nextIndent],[0,0]);
const custom=JSON.parse(JSON.stringify(setup));custom.languages.find(x=>x.id==="basic").extensions.push(".foo");
custom.languages.find(x=>x.id==="basic").words.keyword.push("CUSTOM");
const edit=lang.validate(custom);assert.equal(lang.detect(edit,"test.foo").id,"basic");
assert.equal(lang.lex("CUSTOM",lang.detect(edit,"test.foo"))[0],"keyword");
for(const bad of [{version:2}, {...setup,colors:{...setup.colors,text:{...setup.colors.text,keyword:"url(evil)"}}}, {...setup,languages:[...setup.languages,setup.languages[0]]}]){
 assert.throws(()=>lang.validate(bad));
}
console.log("PASS setup schema, five language lexers, comments/strings/numbers, indentation and custom settings");
'''
    subprocess.run(["node","-e",script,str(ROOT/"Software/apps/atlas_edit_languages.js"),str(ROOT/"Software/apps/atlas_edit_languages.json")],check=True)
if __name__=="__main__":main()

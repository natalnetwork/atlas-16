#!/usr/bin/env python3
"""Native indentation plan vs independent existing JS programming editor."""
import argparse,copy,json,random,tempfile,shutil,subprocess
from pathlib import Path
from hack_ref import Hack
from atlas_atx3_banked import ROOT,first_pass,second_pass
from atlas_indent_setup import encode_indent
from atlas_lex_setup import encode_lex
SRC=ROOT/"Software/os/native_indent_plan.asm"
CONFIG=ROOT/"Software/apps/atlas_edit_languages.json"
CLASSES=["plain","keyword","builtin","constant","number","string","comment","operator"]
def fixtures():
    cfg=json.loads(CONFIG.read_text());modified=copy.deepcopy(cfg)
    b=next(p for p in modified["languages"] if p["id"]=="basic")
    b["extensions"]=[".ab"];b["indent"]["size"]=3;b["indent"]["open"].append("MINE");b["indent"]["close"].append("MINE")
    docs=[
      ("x.bas","IF 1 THEN",None,cfg),("x.bas","  IF 1 THEN\n      PRINT 3\n    ELSE",None,cfg),
      ("x.bas","IF 1 THEN\n  WHILE 3\n    PRINT 1\n WEND\n ENDIF",None,cfg),
      ("x.bas","  REM IF 1 THEN\nPRINT \"IF THEN\"\nIF X THEN ' note",None,cfg),
      ("x.bas","IF X THENX",None,cfg),("x.bas","IF X 1THEN",None,cfg),("x.bas","N=10\n  IF X THEN",8,cfg),
      ("x.bas","  IF X THEN\n     LET A=3",7,cfg),("x.bas","ENDIF",None,cfg),
      ("x.py","def f():\n    if x:\n        print(1)\n        else:",None,cfg),
      ("x.py","if x:\n    # else:\n    print(\"if:\")\n    elif y:",None,cfg),
      ("x.py","\tdef f():",None,cfg),("x.py","    if a: # comment",None,cfg),
      ("x.py","def f():\n  while x:",13,cfg),("x.py","'''if a:\nelse:\n'''\n  else:",None,cfg),
      ("x.c","int main(){\n    if(x){\n      puts(\"}\"); /* { */\n       }}",None,cfg),
      ("x.c","}{{\n   }",None,cfg),("x.c","{\n  /* {\n }*/\n    {",None,cfg),
      ("x.c","   {x} y",5,cfg),("x.c","   }",3,cfg),("x.jack","class M {\n  function void f() {\n  }",None,cfg),
      ("x.asm","   @SCREEN",None,cfg),("x.txt","    word",None,cfg),("x.txt","",0,cfg),
      ("x.bAS","\n",0,cfg),("x.bAS","\n",1,cfg),("x.ab","MINE\n  MINE",None,modified),
      ("x.bas"," "*1024,None,cfg),("x.c","{"*1024,None,cfg),("x.bas","IF 1 THEN\n"*70,None,cfg),
      ("x.py","x=0\n   else:",None,cfg),("x.py","   else:",None,cfg),
    ]
    r=random.Random(1629);parts=["IF X THEN","REM abc","ENDIF","WHILE X","WEND","ELSE","{","}}","print(\"x\")","# comment","if x:","else:","return","/* } */","  ","  0"]
    for i in range(50):
        s="\n".join(" "*r.randrange(7)+r.choice(parts) for _ in range(r.randrange(1,8)))
        caret=r.randrange(len(s)+1) if r.randrange(2) else len(s)
        docs.append(("x"+[".bas",".py",".c",".jack",".asm"][i%5],s,caret,cfg))
    inp=[{"filename":f,"source":s,"caret":len(s) if k is None else k,"setup":c} for f,s,k,c in docs]
    script="""const fs=require('fs');const L=require(process.argv[1]);const input=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(input.map(x=>{const p=L.detect(L.validate(x.setup),x.filename);return {plan:L.indentPlan(x.source,x.caret,p),classes:L.lex(x.source.slice(0,x.caret),p)}})));"""
    raw=subprocess.check_output(["node","-e",script,str(ROOT/"Software/apps/atlas_edit_languages.js")],input=json.dumps(inp).encode())
    data=json.loads(raw);out=[]
    for (f,s,k,c),res in zip(docs,data):
        n=len(s) if k is None else k;plan=res["plan"]
        expected=[plan["start"],plan["end"],int(plan["atEnd"]),plan["oldIndent"],plan["targetIndent"],plan["nextIndent"]]
        w,rules=encode_lex(c,f)
        out.append((encode_indent(c,f),list(map(ord,s)),n,[CLASSES.index(x) for x in res["classes"]],1,expected,w,rules))
    t=encode_indent(cfg,"x.bas")
    for off,val in [(0,0),(1,0),(2,2),(3,len(t)+1),(4,4),(5,0),(5,9),(6,2),(7,129),(8,65),(9,0),(9,48)]:
        bad=t.copy();bad[off]=val;out.append((bad,[65],1,[0],2,[],[],[]))
    out.append((t[:-1],[65],1,[0],2,[],[],[]))
    out.append((t,[65],2,[0,0],2,[],[],[]));out.append((t,[65],1,[8],2,[],[],[]));out.append((t,[0],1,[0],2,[],[],[]))
    return out
class CPU(Hack):
    def read(self,a):
        assert 6515==a or 6560<=a<7168 or 7168<=a<8192 or 9216<=a<10240,("read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        assert 6564<=a<=6655,("write",a,self.pc)
        super().write(a,v)
def main():
    p=argparse.ArgumentParser();p.add_argument("--rtl",action="store_true");p.add_argument("--chain",action="store_true");a=p.parse_args()
    src=["@INDENT_PLAN","0;JMP","(RETURN)","@RETURN","0;JMP"]
    if a.chain:
        src=["@LEX_RETURN","D=A","@6513","M=D","@DOCUMENT_LEX","0;JMP","(LEX_RETURN)","@6514","D=M","@1","D=D-A","@RETURN","D;JNE","@INDENT_PLAN","0;JMP","(RETURN)","@RETURN","0;JMP"]
    src+=SRC.read_text().splitlines()
    if a.chain:
        src+=(ROOT/"Software/os/native_document_lex.asm").read_text().splitlines()+(ROOT/"Software/os/native_word_class.asm").read_text().splitlines()
    l=first_pass(src);sym=l.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==l
    class ChainCPU(CPU):
        def read(self,a):
            if 4096<=a<6208 or 6220<=a<=6246 or 6400<=a<6560 or 8192<=a<9216:return self.ram[a]
            return super().read(a)
        def write(self,a,v):
            if 6144<=a<6208 or 6220<=a<=6246 or 6500<=a<6560 or 8192<=a<10240:self.ram[a]=v&65535;return
            super().write(a,v)
    m=ChainCPU() if a.chain else CPU();steps=0;fixtures_=fixtures()
    if a.chain:fixtures_=[x for x in fixtures_ if x[4]==1]
    for i,(table,source,caret,classes,status,expected,w,rules) in enumerate(fixtures_):
        m.ram[6656:7168]=[0xdead]*512;m.ram[6656:6656+len(table)]=table
        m.ram[7168:8192]=[0xdead]*1024;m.ram[7168:7168+len(source)]=source
        m.ram[9216:10240]=[0xdead]*1024;m.ram[9216:9216+len(classes)]=classes
        if a.chain:
            m.ram[4096:4096+len(w)]=w;m.ram[6400:6500]=rules
            m.ram[6510:6516]=[len(w),len(rules),caret,0,0,0xa55a]
            m.ram[9216:10240]=[0xdead]*1024
        else:m.ram[6515]=len(classes)
        m.ram[6560:6571]=[len(source),caret,len(table),l["RETURN"],0,*([0xa55a]*6)];m.pc=0
        for n in range(12000000 if a.chain else 1000000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",i,source[:100]))
        steps+=n+1;assert m.ram[6564]==status,(i,source,m.ram[6564],status)
        assert m.ram[6565:6571]==(expected if status==1 else [0xa55a]*6),(i,"".join(map(chr,source[:100])),caret,m.ram[6565:6571],expected)
        assert m.ram[6656:6656+len(table)]==table and m.ram[7168:7168+len(source)]==source and m.ram[9216:9216+len(classes)]==classes
    print(f"PASS native {'lexer + ' if a.chain else ''}indent plan {len(fixtures_)} cases, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if a.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                f.write(f"{len(fixtures_)}\n")
                for table,source,caret,classes,st,expected,w,rules in fixtures_:
                    f.write(f"{len(table)} {len(source)} {caret} {len(classes)} {st} {len(w)} {len(rules)}\n"+words(table)+words(source)+words(w)+words(rules)+words(classes)+words(expected if st==1 else [0xa55a]*6))
            subprocess.run(cc+["-g2012","-s","tb_native_indent_plan",f"-Ptb_native_indent_plan.CHAIN={int(a.chain)}","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_indent_plan.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=600)
if __name__=="__main__":main()

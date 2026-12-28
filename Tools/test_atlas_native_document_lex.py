#!/usr/bin/env python3
"""Compare actual Hack native lexing with existing independent JS lexer."""
import argparse,copy,json,random,tempfile,shutil,subprocess
from pathlib import Path
from hack_ref import Hack
from atlas_atx3_banked import ROOT,first_pass,second_pass
from atlas_lex_setup import encode_lex
SRC=ROOT/"Software/os/native_document_lex.asm"
WORD=ROOT/"Software/os/native_word_class.asm"
CONFIG=ROOT/"Software/apps/atlas_edit_languages.json"
CLASSES=["plain","keyword","builtin","constant","number","string","comment","operator"]
def fixtures():
    cfg=json.loads(CONFIG.read_text());modified=copy.deepcopy(cfg)
    b=next(p for p in modified["languages"] if p["id"]=="basic")
    b["extensions"]=[".ab"];b["comments"]["line"]=["!!","'"];b["comments"]["block"]=[["{{","}}"]];b["words"]["keyword"].append("MINE")
    c=next(p for p in modified["languages"] if p["id"]=="c")
    c["comments"]["line"]=["///","//"];c["comments"]["block"]=[["/**","**/"],["/*","*/"]]
    docs=[
      ("x.bas","REM IF A=1\n  IF A=1 THEN\n PRINT 123\n LET S=\"IF \"\"REM\"\" THEN\" ' COMMENT\nENDIF\nIFX=REM\nrem\n",cfg),
      ("x.bas","PRINT \"unterminated\nREM after\nPRINT 2",cfg),
      ("x.bas","IF 1 THEN\n\tWHILE 2\r\nPRINTU OSVERSION()\nWEND\nENDIF",cfg),
      ("x.py","def f(a):\n  # if return\n  return 'if\\\' # text'\n  x=0xFF\n  y=0x\n",cfg),
      ("x.py",'"""hello\nif while # comments\n"""\nprint(12)\n\'\'\'bad',cfg),
      ("x.py","return \"x\\\\\" # trailing\n'bad\\\nnext",cfg),
      ("x.c","int main(){ /* return\n42 */ int x=0xFaUL; // int\nprintf(\"A\\\"B\");\nreturn x;}",cfg),
      ("x.c","0x 0xG 0xcafeuL 12UL 12z 'x' \"escape\\\" /*never",cfg),
      ("x.jack","class Main { function void main() { /*if\n return*/ do Output.printString(\"test\"); return; } }",cfg),
      ("x.jack","let x=32767; // do\nlet s=\"x\\\";\n",cfg),
      ("x.asm","@SCREEN\nD=A\n@R15\nM=D;JNE // comment\n(foo)\n@123\n",cfg),
      ("x.txt","class IF 0x4 123 \n# not configured 'string' + @",cfg),
      ("x.AB","mine IF !! hello\n{{ IF\nTHEN }} MINE\nREM X\n",modified),
      ("x.c","/** doc **/ return /* block */ // line\n/// longer\nint",modified),
      ("x.bas","",cfg),("x.py","A"*65+" + return",cfg),
      ("x.txt"," "*1024,cfg),("x.asm"," " * 1023 + "D",cfg),
      ("x.c","/*"+"x"*1021+"*",cfg),("x.py","'"+ "x"*1023,cfg),
      ("x.bas","\t\r\n   REM only\nA REM B\n",cfg),
    ]
    for f in ("x.txt","x.bas","x.py","x.c","x.jack","x.asm"):
        docs.append((f,"\n".join(chr(c) for c in range(32,127)),cfg))
    r=random.Random(1629)
    parts=["IF","REM","D","return","while","_x","x123","0x","0xff","42","1U"," ", "\t","\n","#","//","/*","*/",'"',"'", "\\", "'''", '"""',"+",";" ,"("]
    for i in range(25):
        docs.append(("x"+[".bas",".py",".c",".jack",".asm"][i%5],"".join(r.choice(parts) for _ in range(r.randrange(4,22))),cfg))
    # Independent existing browser lexer, not a reconstruction in Python.
    inp=[{"filename":f,"source":s,"setup":c} for f,s,c in docs]
    script="""const fs=require('fs');const L=require(process.argv[1]);const input=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(input.map(x=>L.lex(x.source,L.detect(L.validate(x.setup),x.filename)))));"""
    raw=subprocess.check_output(["node","-e",script,str(ROOT/"Software/apps/atlas_edit_languages.js")],input=json.dumps(inp).encode())
    expected=json.loads(raw);out=[]
    for (f,s,c),classes in zip(docs,expected):
        w,rules=encode_lex(c,f);out.append((w,rules,list(map(ord,s)),1,[CLASSES.index(x) for x in classes]))
    w,rules=encode_lex(cfg,"x.c")
    for off,val in [(0,0),(1,0),(2,2),(3,99),(4,9),(5,5),(6,4),(7,4),(8,3),(9,2),(10,16),(11,len(w)+1),(12,5),(13,32),(16,1),(52,0),(92,1)]:
        bad=rules.copy();bad[off]=val;out.append((w,bad,[ord("a")],2,[]))
    # Invalid word setup must fail before even blank document.
    bad=w.copy();bad[0]=0;out.append((bad,rules,[],2,[]))
    bad=w.copy();bad[-1]=0;out.append((bad,rules,[32],2,[]))
    out.append((w,rules[:-1],[32],2,[]))
    out.append((w,rules,[65,0,66],2,[]));out.append((w,rules,[65535],2,[]))
    out.append((w,rules,[65]*1025,2,[]))
    return out
class CPU(Hack):
    def read(self,a):
        assert 4096<=a<6208 or 6220<=a<=6246 or 6400<=a<=6559 or 7168<=a<10240,("read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        assert 6144<=a<6208 or 6220<=a<=6246 or 6500<=a<=6559 or 8192<=a<10240,("write",a,self.pc)
        super().write(a,v)
def main():
    p=argparse.ArgumentParser();p.add_argument("--rtl",action="store_true");a=p.parse_args()
    src=["@DOCUMENT_LEX","0;JMP","(RETURN)","@RETURN","0;JMP"]+SRC.read_text().splitlines()+WORD.read_text().splitlines();l=first_pass(src);sym=l.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==l
    m=CPU();steps=0;fixtures_=fixtures()
    for i,(words,rules,source,status,classes) in enumerate(fixtures_):
        m.ram[4096:6144]=[0xdead]*2048;m.ram[4096:4096+len(words)]=words
        m.ram[6400:6500]=[0xdead]*100;m.ram[6400:6400+len(rules)]=rules
        m.ram[7168:8192]=[0xdead]*1024;m.ram[7168:7168+min(1024,len(source))]=source[:1024]
        m.ram[6510:6516]=[len(words),len(rules),len(source),l["RETURN"],0,0xa55a];m.ram[9216:10240]=[0xa55a]*1024;m.pc=0
        for n in range(10000000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",i,source[:100]))
        steps+=n+1;assert m.ram[6514]==status,(i,source[:100],m.ram[6514],status)
        if status==1:
            assert m.ram[6515]==len(source),(i,m.ram[6515])
            assert m.ram[9216:9216+len(classes)]==classes,(i,"".join(map(chr,source[:100])),[(j,x,y) for j,(x,y) in enumerate(zip(m.ram[9216:9216+len(classes)],classes)) if x!=y][:10])
            assert m.ram[9216+len(classes):10240]==[0xa55a]*(1024-len(classes))
        else:
            assert m.ram[6515]==0xa55a and m.ram[9216:10240]==[0xa55a]*1024
        assert m.ram[4096:4096+len(words)]==words and m.ram[6400:6400+len(rules)]==rules and m.ram[7168:7168+min(1024,len(source))]==source[:1024]
    print(f"PASS native document lex {len(fixtures_)} cases, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if a.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                f.write(f"{len(fixtures_)}\n")
                for word,rules,source,st,classes in fixtures_:f.write(f"{len(word)} {len(rules)} {len(source)} {st} {len(classes)}\n"+words(word)+words(rules)+words(source[:1024])+words(classes))
            subprocess.run(cc+["-g2012","-s","tb_native_document_lex","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_document_lex.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=600)
if __name__=="__main__":main()

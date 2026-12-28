#!/usr/bin/env python3
"""Active protected setup snapshot -> native lexical/indent pipeline."""
import argparse,json,subprocess,shutil,tempfile
from pathlib import Path
from test_atlas_native_setup_load import CPU as LoadCPU,assembled as load_assembled,ROOT,BANKS,WP
from atlas_atx3_banked import first_pass,second_pass
from atlas_editor_setup_pack import encode_bundle
from atlas_lex_setup import encode_lex
from atlas_indent_setup import encode_indent
from atlas_native_edit_colors import encode_theme
CLASSES=["plain","keyword","builtin","constant","number","string","comment","operator"]
CONFIG=ROOT/"Software/apps/atlas_edit_languages.json";SRC=ROOT/"Software/os/native_setup_stage.asm"
class CPU(LoadCPU):
    def read(self,a):
        if 7168<=a<10240:return self.ram[a]
        if 6248<=a<6268:return self.ram[a]
        return super().read(a)
    def write(self,a,v):
        if 6248<=a<6268 or 8192<=a<10240:self.ram[a]=v&65535;return
        super().write(a,v)
def assembled(rtl=False):
    src=(["@R13","A=M","0;JMP"] if rtl else [])+["(RETURN)","@RETURN","0;JMP"]
    for p in (SRC,ROOT/"Software/os/native_setup_load.asm",ROOT/"Software/os/native_document_lex.asm",ROOT/"Software/os/native_word_class.asm",ROOT/"Software/os/native_indent_plan.asm"):
        src+=p.read_text().splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--rtl",action="store_true");args=ap.parse_args()
    cfg=json.loads(CONFIG.read_text());rom,l=assembled();m=CPU();steps=0;count=0
    assert len(rom)<=3900,(len(rom),"shared setup loader/stage validation must fit 3900 words")
    docs=[(0,"a.txt","  hello 42"),(1,"a.bas","IF 1 THEN\n  PRINT \"ENDIF\"\n  ELSE"),(2,"a.py","def f():\n    if 1:\n        else:"),
          (3,"a.c","int main(){ /* } */\n return 0;"),(4,"a.jack","class M {\n  function void f() {"),(5,"a.asm","  @SCREEN\n  D=M;JNE")]
    script="""const fs=require('fs');const L=require(process.argv[1]);const input=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(input.docs.map(x=>{const p=L.detect(L.validate(input.setup),x[1]),s=x[2];return {classes:L.lex(s,p),plan:L.indentPlan(s,s.length,p)}})));"""
    expected=json.loads(subprocess.check_output(["node","-e",script,str(ROOT/"Software/apps/atlas_edit_languages.js")],input=json.dumps({"setup":cfg,"docs":docs}).encode()))
    def run(entry):
        nonlocal steps
        m.pc=l[entry]
        for n in range(500000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",entry,m.pc))
        steps+=n+1
    def load(data,profile):
        m.ram[20]=2;m.ram[44]=12;m.ram[131]=len(data)*2;m.ram[4096:4096+len(data)]=data
        m.ram[3117]=profile;m.ram[3118]=l["RETURN"];run("SETUP_LOAD");assert m.ram[3119]==1
    def stage(profile,want=1):
        nonlocal count
        before=m.ram[3110:3117];writes=m.writes;bank=m.bank
        source=m.ram[7168:8192];classes=m.ram[9216:10240];result=m.ram[6514:6516];plan=m.ram[6564:6571]
        m.ram[3117]=profile;m.ram[3118]=l["RETURN"];run("SETUP_STAGE")
        assert m.ram[3119]==want,(profile,want,m.ram[3119])
        assert m.ram[3110:3117]==before and m.writes==writes and m.ram[7168:8192]==source
        assert m.ram[9216:10240]==classes and m.ram[6514:6516]==result and m.ram[6564:6571]==plan
        assert m.ram[3140]==int(want==1)
        if want!=3:assert m.bank==bank
        count+=1
    stage(0,2)
    for (profile,filename,s),res in zip(docs,expected):
        data=encode_bundle(cfg,profile);load(data,profile)
        m.ram[7168:8192]=[0xdead]*1024;m.ram[7168:7168+len(s)]=list(map(ord,s))
        m.ram[6514:6516]=[0xa55a,0x1234];m.ram[6564:6571]=[0xa55a]*7
        old=m.bank;stage(profile)
        w,rules=encode_lex(cfg,filename);it=encode_indent(cfg,filename);theme=encode_theme(cfg)
        assert m.ram[4096:4096+len(w)]==w and m.ram[6400:6500]==rules and m.ram[6656:6656+len(it)]==it and m.ram[6248:6268]==theme
        selector=m.ram[3110];slot=3111+(selector-1)*3
        assert m.ram[3141:3146]==[m.ram[slot],profile,len(w),100,len(it)]
        # Actual staged setup feeds both native services; no host classification.
        m.ram[6510:6514]=[len(w),100,len(s),l["RETURN"]];run("DOCUMENT_LEX")
        assert m.ram[6514:6516]==[1,len(s)] and m.ram[9216:9216+len(s)]==[CLASSES.index(x) for x in res["classes"]]
        m.ram[6560:6564]=[len(s),len(s),len(it),l["RETURN"]];run("INDENT_PLAN")
        plan=res["plan"];assert m.ram[6564:6571]==[1,plan["start"],plan["end"],int(plan["atEnd"]),plan["oldIndent"],plan["targetIndent"],plan["nextIndent"]]
        stage((profile+1)%6,2)
    # Failed select, malformed active bundle (synthetic memory fault), and
    # failed restore cannot publish staged config.
    active=214+m.ram[3110];m.fail_select=active|WP;stage(5,2)
    saved=m.banks[active][0];m.banks[active][0]=0;stage(5,2);m.banks[active][0]=saved
    m.fail_select=m.bank;stage(5,3);stage(5,3)
    print(f"PASS protected setup staging and native lexer/indent chain {count} stage cases, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if args.rtl:
        rom,l=assembled(True)
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                f.write(f"{len(docs)}\n")
                for (profile,filename,s),res in zip(docs,expected):
                    data=encode_bundle(cfg,profile);w,rules=encode_lex(cfg,filename);it=encode_indent(cfg,filename)
                    f.write(f"{len(data)} {profile} {len(s)} {len(w)} {len(it)}\n")
                    f.write(words(data)+words(list(map(ord,s)))+words([CLASSES.index(x) for x in res["classes"]]))
                    plan=res["plan"];f.write(words([1,plan["start"],plan["end"],int(plan["atEnd"]),plan["oldIndent"],plan["targetIndent"],plan["nextIndent"]]))
            subprocess.run(cc+["-g2012","-s","tb_native_setup_stage","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_setup_stage.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+ret={l['RETURN']}",f"+load={l['SETUP_LOAD']}",f"+stage={l['SETUP_STAGE']}",f"+lex={l['DOCUMENT_LEX']}",f"+indent={l['INDENT_PLAN']}"],check=True,timeout=300)
if __name__=="__main__":main()

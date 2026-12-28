"""Linked editor services must fit the complete resident BASIC/GUI ROM.
The fixture uses an independent physical RAM map and synthetic banks.
"""
import argparse,json,subprocess,tempfile,shutil
from pathlib import Path
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
from atlas_editor_setup_pack import encode_bundle
from atlas_extension_setup import encode_extensions
from atlas_lex_setup import encode_lex
from atlas_indent_setup import encode_indent
from atlas_native_edit_colors import encode_theme
ROOT=Path(__file__).resolve().parents[1]
CLASSES=["plain","keyword","builtin","constant","number","string","comment","operator"]
CONFIG=ROOT/"Software/apps/atlas_edit_languages.json"
class CPU(Hack):
    def __init__(self):
        super().__init__();self.bank=0x4567;self.banks={215:[0xdead]*4096,216:[0xdead]*4096}
        self.writes=0;self.reads=0;self.selects=0;self.fail_select=None
    def read(self,a):
        if a==0x6430:return self.bank
        if 28672<=a<32768:
            b=self.bank&0x3fff
            assert b in self.banks and self.bank&0x4000
            self.reads+=1;return self.banks[b][a-28672]
        assert a in (20,44,131) or 256<=a<2304 or 4096<=a<6867 or 9668<=a<9905,("unexpected resident read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        v&=65535
        if a==0x6430:
            self.selects+=1
            if self.fail_select==v:self.fail_select=None;return
            self.bank=v;return
        if 28672<=a<32768:
            b=self.bank&0x3fff;assert b in self.banks and not(self.bank&0x4000)
            assert self.ram[9668]==0 or b!=214+self.ram[9668],"active setup written"
            assert a-28672<1024
            self.banks[b][a-28672]=v;self.writes+=1;return
        assert 256<=a<2304 or 4096<=a<6867 or 9668<=a<9905,("unexpected resident write",a,self.pc)
        super().write(a,v)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--rtl",action="store_true");args=ap.parse_args()
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    opts=dict(desktop_font=font,desktop_pointer=True,desktop_cursor=True,
              desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
              sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,native_editor_services=True)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);build_boot(p,**opts)
        labels=first_pass((p/"atlas_boot.asm").read_text().splitlines())
        for entry in ("SETUP_LOAD","SETUP_STAGE","DOCUMENT_LEX","INDENT_PLAN","EXTENSION_DETECT"):
            assert entry in labels,("resident service missing",entry)
        rom=[int(w,16) for w in (p/"atlas_boot.hex").read_text().splitlines()]
        assert len(rom)<32768
        m=CPU();steps=0;checks=0
        cfg=json.loads(CONFIG.read_text())
        docs=[(0,"a.txt","  hello 42"),(1,"a.bas",'IF 1 THEN\n  PRINT "ENDIF"\n  ELSE'),
              (2,"a.py","def f():\n    if 1:\n        else:"),(3,"a.c","int main(){ /* } */\n return 0;"),
              (4,"a.jack","class M {\n  function void f() {"),(5,"a.asm","  @SCREEN\n  D=M;JNE")]
        script="""const fs=require('fs');const L=require(process.argv[1]);const input=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(input.docs.map(x=>{const p=L.detect(L.validate(input.setup),x[1]),s=x[2];return {classes:L.lex(s,p),plan:L.indentPlan(s,s.length,p)}})));"""
        oracle=json.loads(subprocess.check_output(["node","-e",script,str(ROOT/"Software/apps/atlas_edit_languages.js")],input=json.dumps({"setup":cfg,"docs":docs}).encode()))
        def run(entry):
            nonlocal steps
            m.pc=labels[entry]
            for i in range(500000):
                m.step(rom[m.pc])
                if m.pc==labels["KEY_POLL"]:break
            else:raise AssertionError((entry,m.pc))
            steps+=i+1
        # Independently selected canary ranges: directory, console shadow,
        # font metadata and actual ATX3 verified code are forbidden writes.
        protected=[(6912,9216),(10000,13604),(3000,3002),(3034,3036),(2368,2784),(14752,16384)]
        for lo,hi in protected:m.ram[lo:hi]=[(i*31+0xa55a)&65535 for i in range(lo,hi)]
        snapshots=[m.ram[lo:hi] for lo,hi in protected]
        for (profile,filename,s),res in zip(docs,oracle):
            manifest=encode_extensions(cfg);m.ram[4096:4096+len(manifest)]=manifest
            m.ram[6776:6776+len(filename)]=list(map(ord,filename))
            m.ram[6840]=len(manifest);m.ram[6841]=len(filename);m.ram[6843]=labels["KEY_POLL"]
            run("EXTENSION_DETECT");assert m.ram[6844:6846]==[1,profile]
            data=encode_bundle(cfg,profile);m.ram[20]=2;m.ram[44]=12;m.ram[131]=len(data)*2;m.ram[4096:4096+len(data)]=data
            m.ram[9675]=profile;m.ram[9676]=labels["KEY_POLL"];run("SETUP_LOAD");assert m.ram[9677]==1,(profile,m.ram[9677],m.ram[9668:9708],m.ram[9763:9765],m.ram[9813:9820])
            m.ram[256:1280]=[0xdead]*1024;m.ram[256:256+len(s)]=list(map(ord,s))
            m.ram[5120:6144]=[0xbeef]*1024
            m.ram[9763:9765]=[0x5555,0x1234];m.ram[9813:9820]=[0x5555]*7
            m.ram[9675]=profile;m.ram[9676]=labels["KEY_POLL"];run("SETUP_STAGE");assert m.ram[9677]==1 and m.ram[9698]==1
            assert m.ram[256:256+len(s)]==list(map(ord,s)) and m.ram[5120:6144]==[0xbeef]*1024
            assert m.ram[9763:9765]==[0x5555,0x1234] and m.ram[9813:9820]==[0x5555]*7
            w,rules=encode_lex(cfg,filename);it=encode_indent(cfg,filename);theme=encode_theme(cfg)
            assert m.ram[4096:4096+len(w)]==w and m.ram[6144:6244]==rules and m.ram[6244:6244+len(it)]==it and m.ram[6756:6776]==theme
            m.ram[9759:9763]=[len(w),100,len(s),labels["KEY_POLL"]];run("DOCUMENT_LEX")
            assert m.ram[9763:9765]==[1,len(s)] and m.ram[5120:5120+len(s)]==[CLASSES.index(x) for x in res["classes"]]
            m.ram[9809:9813]=[len(s),len(s),len(it),labels["KEY_POLL"]];run("INDENT_PLAN")
            plan=res["plan"];assert m.ram[9813:9820]==[1,plan["start"],plan["end"],int(plan["atEnd"]),plan["oldIndent"],plan["targetIndent"],plan["nextIndent"]]
            for (lo,hi),old in zip(protected,snapshots):assert m.ram[lo:hi]==old,(profile,lo,hi);checks+=hi-lo
            assert m.bank==0x4567
        # Resident max profile length is explicit, never copies across the
        # adjacent committed class array. A 1025-word attempt is rejected.
        before=m.ram[9668:9675];writes=m.writes;m.ram[131]=2050;m.ram[4100]=1025;m.ram[9675]=5
        run("SETUP_LOAD");assert m.ram[9677]==2 and m.writes==writes and m.ram[9668:9675]==before and m.ram[9698]==0
        print(f"PASS resident all six editor profile chains in {len(rom)}-word linked BASIC/GUI ROM, {steps} Hack instructions, {checks} protected RAM comparisons; synthetic banks only")
        if args.rtl:
            # Patch only ROM0..2 in the fixture, preserving the actual
            # linked image and all service addresses. Ordinary Hack
            # instructions load the trusted target from fixture RAM13.
            fixture_rom=rom.copy();fixture_rom[:3]=[13,0xfc20,0xea87]
            (p/"fixture_rom.hex").write_text("".join(f"{w:04x}\n" for w in fixture_rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (p/"vectors").open("w") as out:
                out.write(f"{len(docs)}\n")
                for (profile,filename,s),res in zip(docs,oracle):
                    data=encode_bundle(cfg,profile);w,rules=encode_lex(cfg,filename);it=encode_indent(cfg,filename);manifest=encode_extensions(cfg)
                    out.write(f"{len(data)} {profile} {len(s)} {len(w)} {len(it)} {len(manifest)} {len(filename)}\n")
                    out.write(words(manifest)+words(list(map(ord,filename)))+words(data)+words(list(map(ord,s)))+words([CLASSES.index(x) for x in res["classes"]]))
                    plan=res["plan"];out.write(words([1,plan["start"],plan["end"],int(plan["atEnd"]),plan["oldIndent"],plan["targetIndent"],plan["nextIndent"]]))
            tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
            cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
            vv=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
            subprocess.run(cc+["-g2012","-s","tb_native_editor_resident","-o",str(p/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_editor_resident.sv")],check=True)
            subprocess.run(vv+[str(p/"tb"),f"+rom={p/'fixture_rom.hex'}",f"+fixture={p/'vectors'}",f"+ret={labels['KEY_POLL']}",f"+load={labels['SETUP_LOAD']}",f"+stage={labels['SETUP_STAGE']}",f"+lex={labels['DOCUMENT_LEX']}",f"+indent={labels['INDENT_PLAN']}",f"+ext={labels['EXTENSION_DETECT']}"],check=True,timeout=300)

if __name__=="__main__":main()

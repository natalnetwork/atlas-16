#!/usr/bin/env python3
"""Actual native filename extension detection vs configurable JS profile selection."""
import argparse,copy,json,tempfile,shutil,subprocess
from pathlib import Path
from hack_ref import Hack
from atlas_atx3_banked import ROOT,first_pass,second_pass
from atlas_extension_setup import encode_extensions
CONFIG=ROOT/"Software/apps/atlas_edit_languages.json";SRC=ROOT/"Software/os/native_extension_detect.asm"
IDS=["plain","basic","python","c","jack","hack"]
def fixtures():
    cfg=json.loads(CONFIG.read_text());modified=copy.deepcopy(cfg);modified["languages"][0]["extensions"]=[".ab",".BAS2"]
    files=["A.BAS","a.basic","A.PY","a.c","a.h","x.CC","x.CPP","x.JACK","x.ASM","x.txt","unknown","a.b.C","foo.","a.basx",".bas",".PY","A..BAS","a.Bas","a.bAs2"," x .asm"]
    items=[(c,f) for c in (cfg,modified) for f in files]
    inp=[{"setup":c,"filename":f} for c,f in items]
    script="""const fs=require('fs');const L=require(process.argv[1]);const input=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(input.map(x=>L.detect(L.validate(x.setup),x.filename).id)));"""
    expected=json.loads(subprocess.check_output(["node","-e",script,str(ROOT/"Software/apps/atlas_edit_languages.js")],input=json.dumps(inp).encode()))
    out=[(encode_extensions(c),list(map(ord,f)),1,IDS.index(x)) for (c,f),x in zip(items,expected)]
    t=encode_extensions(cfg)
    for off,val in [(0,0),(1,0),(2,2),(3,len(t)+1),(4,81),(5,1),(6,0),(6,6),(7,0),(7,13),(8,46),(8,65),(8,0)]:
        b=t.copy();b[off]=val;out.append((b,list(map(ord,"X.BAS")),2,0xa55a))
    out.append((t[:-1],list(map(ord,"X.BAS")),2,0xa55a))
    for f in ("","x\x00.bas","x\n.bas","x"*65):out.append((t,list(map(ord,f)),2,0xa55a))
    # Conflicting same extension record injected after valid match: reject.
    b=t.copy();b.extend((2,3,98,97,115));b[3]=len(b);b[4]+=1
    out.append((b,list(map(ord,"x.BAS")),2,0xa55a))
    return out
class CPU(Hack):
    def read(self,a):
        assert 4096<=a<5120 or 6144<=a<6208 or 6220<=a<=6246,("read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        assert 6224<=a<=6246,("write",a,self.pc)
        super().write(a,v)
def main():
    p=argparse.ArgumentParser();p.add_argument("--rtl",action="store_true");a=p.parse_args()
    src=["@EXTENSION_DETECT","0;JMP","(RETURN)","@RETURN","0;JMP"]+SRC.read_text().splitlines();l=first_pass(src);sym=l.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==l
    m=CPU();steps=0;fixtures_=fixtures()
    for i,(table,filename,status,profile) in enumerate(fixtures_):
        m.ram[4096:5120]=[0xdead]*1024;m.ram[4096:4096+len(table)]=table
        m.ram[6144:6208]=[0xdead]*64;m.ram[6144:6144+min(64,len(filename))]=filename[:64]
        m.ram[6220:6226]=[len(table),len(filename),0,l["RETURN"],0,0xa55a];m.pc=0
        for n in range(100000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",i))
        steps+=n+1;assert m.ram[6224:6226]==[status,profile],(i,filename,m.ram[6224:6226],status,profile)
        assert m.ram[4096:4096+len(table)]==table and m.ram[6144:6144+min(64,len(filename))]==filename[:64]
    print(f"PASS native extension selection {len(fixtures_)} cases, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if a.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                f.write(f"{len(fixtures_)}\n")
                for table,name,st,profile in fixtures_:f.write(f"{len(table)} {len(name)} 0 {st} {profile}\n"+words(table)+words(name[:64]))
            subprocess.run(cc+["-g2012","-s","tb_native_word_class","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_word_class.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=60)
if __name__=="__main__":main()

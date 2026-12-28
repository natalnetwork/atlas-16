#!/usr/bin/env python3
"""Native configured identifier classification; independent JSON oracle."""
import argparse,copy,json,random,tempfile,shutil,subprocess
from pathlib import Path
from hack_ref import Hack
from atlas_atx3_banked import ROOT,first_pass,second_pass
from atlas_word_setup import encode_profile
SRC=ROOT/"Software/os/native_word_class.asm"
CONFIG=ROOT/"Software/apps/atlas_edit_languages.json"
def fixtures():
    cfg=json.loads(CONFIG.read_text());out=[];r=random.Random(1629)
    for p in cfg["languages"]:
        table=encode_profile(cfg,"test"+p["extensions"][0])
        fold=lambda s:s.upper() if p["caseInsensitive"] else s
        maps={k:{fold(w) for w in p["words"][k]} for k in ("keyword","builtin","constant")}
        linewords={fold(w) for w in p["comments"]["lineWords"]}
        for k,words in p["words"].items():
            for word in words:
                for t in (word,word.lower(),word+"X"):
                    for blank in (0,1):
                        z=fold(t);kind=6 if blank and z in linewords else next((i for i,k in enumerate(("keyword","builtin","constant"),1) if z in maps[k]),0)
                        out.append((table,t,blank,1,kind))
        for _ in range(20):
            t="V"+str(r.randrange(65536));out.append((table,t,0,1,0))
    table=encode_profile(cfg,"x.BAS")
    for off,val in [(0,0),(1,0),(2,2),(3,2),(4,129),(5,len(table)+1),(6,9),(7,0),(7,65),(8,0),(8,48),(9,127)]:
        bad=table.copy();bad[off]=val;out.append((bad,"IF",0,2,0xa55a))
    out.append((table[:-1],"IF",0,2,0xa55a));out.append((table+[0],"IF",0,2,0xa55a))
    out.extend((table,t,0,2,0xa55a) for t in ("","0X","IF Z","A\x00","A"*65))
    out.append((table,"REM",2,2,0xa55a))
    # Edited setup is data, not a hardcoded keyword list.
    modified=copy.deepcopy(cfg);basic=next(p for p in modified["languages"] if p["id"]=="basic")
    basic["extensions"]=[".ab"];basic["words"]["keyword"].append("MINE")
    edited=encode_profile(modified,"program.AB")
    out.extend([(edited,"mine",0,1,1),(encode_profile(modified,"program.bas"),"IF",0,1,0),
                (encode_profile(cfg,"file.txt"),"WHILE",0,1,0),(edited,"mineX",1,1,0)])
    for mutator in (lambda x:x.update(version=2),lambda x:x["languages"][1]["extensions"].append(".bas"),
                    lambda x:x["languages"][0]["words"]["keyword"].append("bad token")):
        bad=copy.deepcopy(cfg);mutator(bad)
        try:encode_profile(bad,"x.bas")
        except ValueError:pass
        else:raise AssertionError("invalid setup accepted")
    return out
class CPU(Hack):
    def read(self,a):
        assert 4096<=a<6144 or 6144<=a<6208 or 6220<=a<=6246,("read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        assert 6224<=a<=6246,("write",a,self.pc)
        super().write(a,v)
def main():
    p=argparse.ArgumentParser();p.add_argument("--rtl",action="store_true");a=p.parse_args()
    src=["@WORD_CLASS","0;JMP","(RETURN)","@RETURN","0;JMP"]+SRC.read_text().splitlines();l=first_pass(src);sym=l.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==l
    m=CPU();steps=0
    for table,t,blank,status,kind in fixtures():
        words=list(map(ord,t));m.ram[4096:6144]=[0xdead]*2048;m.ram[4096:4096+len(table)]=table
        m.ram[6144:6208]=[0xdead]*64;m.ram[6144:6144+min(64,len(words))]=words[:64]
        m.ram[6220:6226]=[len(table),len(words),blank,l["RETURN"],0,0xa55a];m.pc=0
        for n in range(250000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",t))
        steps+=n+1;assert m.ram[6224:6226]==[status,kind],(t,blank,m.ram[6224:6226],status,kind)
        assert m.ram[4096:4096+len(table)]==table and m.ram[6144:6144+min(64,len(words))]==words[:64]
    print(f"PASS native word classifier {len(fixtures())} cases, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if a.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                fixtures_=fixtures();f.write(f"{len(fixtures_)}\n")
                for table,token,blank,st,kind in fixtures_:f.write(f"{len(table)} {len(token)} {blank} {st} {kind}\n"+words(table)+words(list(map(ord,token[:64]))))
            subprocess.run(cc+["-g2012","-s","tb_native_word_class","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_word_class.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=420)
if __name__=="__main__":main()

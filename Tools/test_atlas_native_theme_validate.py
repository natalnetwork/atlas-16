"""Actual Hack code checks native ASC1 theme words before any renderer use."""
import argparse,json,tempfile,shutil,subprocess
from pathlib import Path
from hack_ref import Hack
from atlas_atx3_banked import ROOT,first_pass,second_pass
from atlas_native_edit_colors import encode_theme
SRC=ROOT/"Software/os/native_theme_validate.asm"
def fixtures():
    theme=encode_theme(json.loads((ROOT/"Software/apps/atlas_edit_languages.json").read_text()))
    out=[(theme,1),(theme[:-1],2),(theme+[0],2)]
    for i,v in [(0,0),(1,0),(2,2),(3,7)]+[(i,16) for i in range(4,12)]+[(i,256) for i in range(12,20)]+[(i,65535) for i in range(4,20)]:
        bad=theme.copy();bad[i]=v;out.append((bad,2))
    out.append((theme[:4]+[0]*16,1));out.append((theme[:4]+[15]*8+[255]*8,1))
    return out
class CPU(Hack):
    def read(self,a):
        assert 4096<=a<4116 or 6220<=a<=6246,("read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        assert a==6224 or 6226<=a<=6246,("write",a,self.pc)
        super().write(a,v)
def main():
    p=argparse.ArgumentParser();p.add_argument("--rtl",action="store_true");a=p.parse_args()
    src=["@THEME_VALIDATE","0;JMP","(RETURN)","@RETURN","0;JMP"]+SRC.read_text().splitlines();l=first_pass(src);sym=l.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==l
    m=CPU();steps=0
    for table,status in fixtures():
        m.ram[4096:4117]=[0xdead]*21;m.ram[4096:4096+len(table)]=table
        m.ram[6220]=len(table);m.ram[6223]=l["RETURN"];m.ram[6224]=0;m.pc=0
        for n in range(1000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError("timeout")
        steps+=n+1;assert m.ram[6224]==status,(table,m.ram[6224],status)
        assert m.ram[4096:4096+len(table)]==table
    print(f"PASS native theme validation {len(fixtures())} cases, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if a.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                fixtures_=fixtures();f.write(f"{len(fixtures_)}\n")
                for table,st in fixtures_:f.write(f"{len(table)} 0 0 {st} 42330\n"+words(table))
            subprocess.run(cc+["-g2012","-s","tb_native_word_class","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_word_class.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=60)
if __name__=="__main__":main()

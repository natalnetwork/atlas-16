#!/usr/bin/env python3
"""Actual synchronous-fetch RTL CPU + fixture RAM, no mock parser."""
import shutil,subprocess,tempfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from hackasm import first_pass
ROOT=Path(__file__).resolve().parents[1]
def cases():
    r=[]
    def case(cmd,status,msg,count,addr=-1,value=0,inject=-1):
        r.append((cmd,status,msg,count,addr,value,inject))
    case("MONITOR",55,"ASM/DISASM PUT/LIST LEN CLR",0)
    case("LIST 0",61,"MONITOR RANGE",0)
    case("PUT @32768",54,"MONITOR SYNTAX",0)
    case("PUT @32767",56,"0x7FFF",1,14200,0x7fff)
    case("PUT D=M+1;JGT",56,"0xFDD1",2,14201,0xfdd1)
    case("LIST 0",57,"@32767",2)
    case("LIST 1",57,"D=M+1;JGT",2)
    case("ASM @0",52,"0x0000",2)
    case("DISASM FDD1",53,"D=M+1;JGT",2)
    for i in range(2,128):case(f"PUT @{i}",56,f"0x{i:04X}",i+1,14200+i,i)
    case("LEN",59,"WORDS 128",128)
    case("PUT @1",60,"MONITOR FULL",128)
    case("LIST 127",57,"@127",128)
    case("LIST 128",61,"MONITOR RANGE",128)
    case("CLR",58,"MONITOR CLEARED",0)
    case("LIST 0",61,"MONITOR RANGE",0)
    case("PUT @42",56,"0x002A",1,14200,42)
    for invalid in (129,32767,32768,65535):
        case("PUT @1",61,"MONITOR RANGE",invalid,inject=invalid)
        case("LIST 0",61,"MONITOR RANGE",invalid)
        case("MONLEN",61,"MONITOR RANGE",invalid)
    case("MONCLR",58,"MONITOR CLEARED",0)
    return r
def main():
    tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
    if (tool/"bin/iverilog").exists():
        iv=[str(tool/"bin/iverilog"),"-B",str(lib)];vvp=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        iv=[shutil.which("iverilog")];vvp=[shutil.which("vvp")]
        if not all(iv+vvp):raise SystemExit("Icarus Verilog required")
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);build=build_boot(p,monitor=True)
        labels=first_pass((p/"atlas_boot.asm").read_text().splitlines())
        rows=cases()
        with (p/"monitor.vec").open("w") as f:
            f.write(" ".join(str(labels[x]) for x in ("SHELL_INIT","KEY_POLL","SHELL_DISPATCH","SHELL_START_OUTPUT"))+f" {len(rows)}\n")
            for cmd,result,msg,count,addr,val,inject in rows:
                out=[ord(x) for x in "\n"+msg+"\nATLAS> "]+[0]
                out.extend([0xdead]*(41-len(out)))
                chars=[ord(x) for x in cmd]+[0]*(24-len(cmd))
                f.write(" ".join(map(str,[len(cmd),result,count,addr,val,inject]+chars+out))+"\n")
        exe=p/"monitor.vvp"
        subprocess.run([*iv,"-g2012","-s","tb_atlas_monitor_buffer",f"-Ptb_atlas_monitor_buffer.ROM_WORDS={build['rom_words']}","-o",str(exe),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_atlas_monitor_buffer.sv")],check=True)
        subprocess.run([*vvp,str(exe),f"+ROM={p/'atlas_boot.hex'}",f"+VEC={p/'monitor.vec'}"],check=True)
if __name__=="__main__":main()

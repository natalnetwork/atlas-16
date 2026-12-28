#!/usr/bin/env python3
"""Actual synchronous-fetch guest RTL; independent label/fixup expectations."""
import argparse,shutil,subprocess,tempfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from hackasm import first_pass
ROOT=Path(__file__).resolve().parents[1]
def vectors():
    program=[];tags=[];rows=[];symbols=0
    def add(cmd,status,msg,writes=0,inject=-1):
        rows.append((cmd,status,msg,symbols,writes,inject,list(zip(program,tags))))
    add("ASM @LOOP",64,"UNDEFINED LABEL")
    for name,value in [("SCREEN",16384),("KBD",24576),("SP",0),("R15",15)]:
        add("ASM @"+name,52,f"0x{value:04X}")
        add("LABEL "+name,54,"MONITOR SYNTAX")
    symbols=1;program.append(0);tags.append(1);add("PUT @EXIT",62,"FORWARD LABEL",1)
    add("LIST 0",65,"UNRESOLVED LABEL")
    program.append(0xea87);tags.append(0);add("PUT 0;JMP",56,"0xEA87",1)
    program.append(0);tags.append(1);add("PUT @EXIT",62,"FORWARD LABEL",1)
    symbols=2;add("LABEL LOOP",63,"LABEL DEFINED")
    program.append(3);tags.append(0);add("PUT @LOOP",56,"0x0003",1)
    program[0]=program[2]=4;tags[0]=tags[2]=0;add("LABEL EXIT",63,"LABEL DEFINED",2)
    add("LIST 0",57,"@4");add("LIST 2",57,"@4");add("ASM @EXIT",52,"0x0004")
    add("LABEL EXIT",66,"DUPLICATE LABEL");add("LABEL 9BAD",54,"MONITOR SYNTAX")
    program.clear();tags.clear();symbols=0;add("CLR",58,"MONITOR CLEARED")
    for i in range(128):
        symbols=1;program.append(0);tags.append(1);add("PUT @END",62,"FORWARD LABEL",1)
    add("PUT @END",60,"MONITOR FULL")
    program[:]=[128]*128;tags[:]=[0]*128;add("LABEL END",63,"LABEL DEFINED",128)
    add("LIST 127",57,"@128")
    program.clear();tags.clear();symbols=0;add("CLR",58,"MONITOR CLEARED")
    for i in range(16):
        symbols=i+1;add(f"LABEL L{i}",63,"LABEL DEFINED")
    add("LABEL EXTRA",67,"SYMBOL TABLE FULL");add("PUT @EXTRA",67,"SYMBOL TABLE FULL")
    for corrupt in (17,32767,32768,65535):
        symbols=corrupt;add("LABEL A",61,"MONITOR RANGE",inject=corrupt)
        add("PUT @A",61,"MONITOR RANGE")
    symbols=0;add("CLR",58,"MONITOR CLEARED")
    program.append(42);tags.append(0);add("PUT @42",56,"0x002A",1)
    add("LIST 0",57,"@42")
    return rows
def hex_vectors():
    rows=[];program=[]
    def add(cmd,status,msg,writes=0):
        rows.append((cmd,status,msg,0,writes,-1,[(w,0) for w in program]))
    for word in (0,0x7fff,0xea87,0xfdd1,0xec10,0x6000):
        program.append(word);add(f"PUTHEX {word:04x}",56,f"0x{word:04X}",1)
    program.append(42);add("puthex 0x002a",56,"0x002A",1)
    for value in ("8000","FFFF","DFFF","123","12345","Q123","0xZZZZ"):
        add("PUTHEX "+value,54,"MONITOR SYNTAX")
    add("LIST 3",57,"D=M+1;JGT")
    for word in range(len(program),128):
        program.append(word);add(f"PUTHEX {word:04X}",56,f"0x{word:04X}",1)
    add("PUTHEX 1234",60,"MONITOR FULL")
    add("LIST 127",57,"@127")
    program.clear();add("CLR",58,"MONITOR CLEARED")
    add("LIST 0",61,"MONITOR RANGE")
    return rows
def main():
    cli=argparse.ArgumentParser();cli.add_argument("--hex-import",action="store_true");args=cli.parse_args()
    tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
    if (tool/"bin/iverilog").exists():
        iv=[str(tool/"bin/iverilog"),"-B",str(lib)];vvp=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        iv=[shutil.which("iverilog")];vvp=[shutil.which("vvp")]
        if not all(iv+vvp):raise SystemExit("Icarus Verilog required")
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);build=build_boot(p,monitor_symbols=True,monitor_import=args.hex_import)
        labels=first_pass((p/"atlas_boot.asm").read_text().splitlines())
        rows=hex_vectors() if args.hex_import else vectors()
        with (p/"symbols.vec").open("w") as f:
            f.write(" ".join(str(labels[x]) for x in ("SHELL_INIT","KEY_POLL","SHELL_DISPATCH","SHELL_START_OUTPUT"))+f" {len(rows)}\n")
            for cmd,status,msg,symbols,writes,inject,program in rows:
                out=[ord(x) for x in "\n"+msg+"\nATLAS> "]+[0]
                out.extend([0xdead]*(41-len(out)))
                chars=[ord(x) for x in cmd]+[0]*(24-len(cmd))
                f.write(" ".join(map(str,[len(cmd),status,len(program),-1,0,-1,symbols,writes,inject]+chars+out+[x for pair in program for x in pair]))+"\n")
        exe=p/"symbols.vvp"
        subprocess.run([*iv,"-g2012","-s","tb_atlas_monitor_buffer",f"-Ptb_atlas_monitor_buffer.ROM_WORDS={build['rom_words']}","-Ptb_atlas_monitor_buffer.SYMBOL_PROFILE=1","-o",str(exe),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_atlas_monitor_buffer.sv")],check=True)
        subprocess.run([*vvp,str(exe),f"+ROM={p/'atlas_boot.hex'}",f"+VEC={p/'symbols.vec'}"],check=True)
if __name__=="__main__":main()

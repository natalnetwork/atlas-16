#!/usr/bin/env python3
"""Actual Hack CPU RTL: exact assembly + all 65,536 disassembly inputs."""
import shutil,subprocess,tempfile
from pathlib import Path
from build_atlas_os_boot import first_pass,second_pass
from atlas_monitor_asm import monitor_asm
from test_atlas_monitor_guest import assembly_cases,asm
ROOT=Path(__file__).resolve().parents[1]
def main():
    tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
    if (tool/"bin/iverilog").exists():
        iv=[str(tool/"bin/iverilog"),"-B",str(lib)];vvp=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        iv=[shutil.which("iverilog")];vvp=[shutil.which("vvp")]
        if not all(iv+vvp):raise SystemExit("Icarus Verilog required")
    src=["@STOP","0;JMP","(STOP)","@STOP","0;JMP"]+monitor_asm().splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels
    cases=assembly_cases()
    # Canonical C words from the independent ISA specification; all A
    # numbers are legal. Every other word is a rejected C encoding.
    decode={int("111"+c+d+j,2):(dest+"=" if dest else "")+comp+(";"+jump if jump else "")
            for comp,c in asm.COMP_TABLE.items() for dest,d in asm.DEST_TABLE.items()
            for jump,j in asm.JUMP_TABLE.items()}
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);(p/"monitor.hex").write_text("".join(f"{w:04x}\n" for w in rom))
        with (p/"vectors").open("w") as f:
            f.write(f"{labels['MON_ASSEMBLE']} {labels['MON_DISASSEMBLE']} {labels['STOP']} {len(cases)+65536}\n")
            for token,wanted in cases:
                source=list(map(ord,token))+[0]*(24-len(token))
                f.write(" ".join(map(str,[0,len(token),0,int(wanted is not None),wanted or 0,0]+source+[0]*12))+"\n")
            for word in range(65536):
                token=f"@{word}" if word<32768 else decode.get(word)
                chars=list(map(ord,token or ""));f.write(" ".join(map(str,[1,0,word,int(token is not None),0,len(chars)]+[0]*24+chars+[0]*(12-len(chars))))+"\n")
        exe=p/"monitor.vvp"
        subprocess.run(iv+["-g2012","-s","tb_atlas_monitor_mnemonics",f"-Ptb_atlas_monitor_mnemonics.ROM_WORDS={len(rom)}","-o",str(exe),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_atlas_monitor_mnemonics.sv")],check=True)
        subprocess.run(vvp+[str(exe),f"+ROM={p/'monitor.hex'}",f"+VEC={p/'vectors'}"],check=True,timeout=600)
if __name__=="__main__":main()

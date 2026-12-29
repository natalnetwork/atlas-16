"""Linked banked probe on the actual optional atlas16_top; no physical access."""
import argparse,subprocess,tempfile,struct
from pathlib import Path
from atlas_instruction_linker import link
ROOT=Path(__file__).resolve().parents[1]
def fixture():
    common="""@25634
M=0
@16
M=0
@17
M=0
@18
M=0
@20
M=0
@21
M=0
@22
M=0
@23
M=0
@24
M=0
@G0
0;JMP
(C0)
@G1
0;JMP
(C1)
@IRQ_TIMER
D=A
@25722
M=D
@4
D=A
@25713
M=D
@1000
D=A
@25633
M=D
@G2
0;JMP
(IRQ_TIMER)
@23
M=M+1
@25634
M=0
@25635
M=1
@4
D=A
@25715
M=D
@25717
M=1
(FAIL)
@FAIL
0;JMP
"""
    pages=[]
    for i,marker in enumerate((101,202,303)):
        s=f"(P{i})\n@{marker}\nD=A\n@{16+i}\nM=D\n@25760\nD=M\n@{20+i}\nM=D\n"
        if i<2:s+=f"@C{i}\n0;JMP\n"
        else:s+="""@25634
M=1
@25712
M=1
(P2_LOOP)
@23
D=M
@P2_WAIT
D;JEQ
@24
M=1
(P2_WAIT)
@24576
D=M
@1
D=D-A
@INVALID_SEL
D;JEQ
@24576
D=M
@2
D=D-A
@BAD_IRQ
D;JEQ
@P2_LOOP
0;JMP
(INVALID_SEL)
@25760
M=0
@25
M=1
@P2_LOOP
0;JMP
(BAD_IRQ)
@24576
D=A
@25722
M=D
@25634
M=1
(BAD_WAIT)
@BAD_WAIT
0;JMP
"""
        pages.append(s)
    raw,meta,_=link(common,pages,{f"G{i}":(i,f"P{i}") for i in range(3)},25760,"FAIL",preserve_d_scratch=9998)
    return list(struct.unpack(f"<{len(raw)//2}H",raw))
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--verilator",type=Path,required=True);a.add_argument("--invalid-fixture",action="store_true");opt=a.parse_args()
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);(p/"fixture.hex").write_text("".join(f"{w:04x}\n" for w in fixture()))
        hw=ROOT/"Hardware";sources=[hw/"hack_cpu.sv",hw/"atlas16_top.sv",hw/"tb_atlas_overlay_top.sv"]
        subprocess.run([str(opt.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module","tb_atlas_overlay_top",f"-GINVALID_FIXTURE={int(opt.invalid_fixture)}","--Mdir",str(p/"obj"),"-j","2","-I"+str(hw),"-y",str(hw),"-y",str(hw/"experimental"),*map(str,sources)],check=True,timeout=300)
        subprocess.run([str(p/"obj/Vtb_atlas_overlay_top"),f"+fixture={p/'fixture.hex'}"],check=True,timeout=180)
if __name__=="__main__":main()

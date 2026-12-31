"""Exercise both overlay capacities on the actual atlas16_top (not a board)."""
import argparse
import subprocess
import tempfile
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from hackasm import first_pass, second_pass

def fixture(pages):
    words=[((i*73)^0xa5a5^((i>>16)*0x6b7d))&65535 for i in range(24576+8192*pages)]
    def at(offset, source):
        lines=source.splitlines()
        code=[int(w,2) for w in second_pass(lines,first_pass(lines))]
        words[offset:offset+len(code)]=code
    for bank in range(pages):
        gate=64+32*bank
        prep=""
        if bank==pages-1:
            # Timer vector common, reload, unmask timer IRQ.
            prep="@512\nD=A\n@25722\nM=D\n@4\nD=A\n@25713\nM=D\n@100\nD=A\n@25633\nM=D\n"
        at(gate,prep+f"@{bank}\nD=A\n@25760\nM=D\n@24576\n0;JMP")
        end=f"@{gate+32}\n0;JMP" if bank!=pages-1 else "@25634\nM=1\n@25712\nM=1\n@24592\n0;JMP"
        at(24576+8192*bank,f"@{100+bank}\nD=A\n@{16+bank}\nM=D\n@25760\nD=M\n@{24+bank}\nM=D\n"+end)
        if bank==pages-1:
            # Loop after enable, then execute the very last physical ROM word.
            at(24576+8192*bank+16,"@32\nD=M\n@24592\nD;JEQ\n@32767\n0;JMP")
            # At 32767 load constant; PC wraps into common; nonzero RAM32
            # selects completion route without reinitializing. The testbench
            # separately requires a retirement of this final physical word.
            words[-1]=0x1234
    at(0,"@32\nD=M\n@48\nD;JNE\n@40\nM=0\n@32\nM=0\n@25634\nM=0\n@64\n0;JMP")
    at(48,"@4660\nD=A\n@40\nM=D\n@52\n0;JMP")
    at(512,"@25760\nD=M\n@32\nM=D\n@25634\nM=0\n@25635\nM=1\n@4\nD=A\n@25715\nM=D\n@25717\nM=1")
    return words

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verilator",type=Path,required=True)
    p.add_argument("--pages",type=int,choices=(4,8),default=8)
    p.add_argument("--top-source",type=Path,default=ROOT/"Hardware/atlas16_top.sv")
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);rom=path/"fixture.hex"
        rom.write_text("".join(f"{w:04x}\n" for w in fixture(a.pages)))
        hw=ROOT/"Hardware"
        subprocess.run([str(a.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module","tb_atlas_overlay_top8",f"-GPAGES={a.pages}","--Mdir",str(path/"obj"),"-j","4","-I"+str(hw),"-y",str(hw),"-y",str(hw/"experimental"),str(hw/"tb_atlas_overlay_top8.sv"),str(a.top_source.resolve())],check=True,timeout=300)
        subprocess.run([str(path/"obj/Vtb_atlas_overlay_top8"),f"+fixture={rom}"],check=True,timeout=180)
if __name__=="__main__":main()

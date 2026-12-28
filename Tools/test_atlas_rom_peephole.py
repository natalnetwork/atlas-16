"""Private-RAM compare-chain and ATX3 return-tail compaction."""
import re
from atlas_rom_peephole import compact
import build_atlas_os_boot  # assembler path
from hackasm import first_pass,second_pass
from hack_ref import Hack

def assemble(src):
    lines=src.splitlines();labels=first_pass(lines);return [int(w,2) for w in second_pass(lines,labels)],labels
def run(src,ram):
    code,labels=assemble(src);c=Hack();c.ram[1000]=ram
    for _ in range(500):
        if c.pc==labels["END"]:return c.d,c.ram[1001]
        c.step(code[c.pc])
    raise AssertionError("loop")
def test_compare():
    rows=[]
    for i,(v,jump) in enumerate([(7,"JLT"),(3,"JEQ"),(25,"JGT"),(17,"JNE")]):
        rows.extend([f"@1000","D=M",f"@{v}","D=D-A",f"@RESULT{i}",f"D;{jump}"])
    rows+=["@RESULT4","0;JMP"]
    for i in range(5):rows.extend([f"(RESULT{i})",f"@{i}","D=A","@1001","M=D","@END","0;JMP"])
    src="\n".join(rows+["(END)","@END","0;JMP"])+"\n";out=compact(src)
    assert len(assemble(src)[0])-len(assemble(out)[0])>=6
    for x in (0,1,3,7,17,25,26,32767,32768,65535,32770):assert run(src,x)==run(out,x)
    for r in ("20","16384","25600","28672"):
        a=f"@{r}\nD=M\n@7\nD=D-A\n@R\nD;JEQ\n@{r}\nD=M\n@8\nD=D-A\n@R\nD;JEQ\n(R)\n@R\n0;JMP\n"
        assert compact(a)==a
    # Labels and intervening writes must block the transform.
    for sep in ("(EXTERNAL)\n","@1000\nM=0\n"):
        a="@1000\nD=M\n@7\nD=D-A\n@R\nD;JEQ\n"+sep+"@1000\nD=M\n@8\nD=D-A\n@R\nD;JEQ\n(R)\n@R\n0;JMP\n"
        assert compact(a).count("D=M")==2

def test_push():
    def block(n):return f"@A3E_{n}_DONE\nD=A\n@2816\nM=D\n@A3E_PUSH\n0;JMP\n(A3E_{n}_DONE)\n@A3E_NEXT\n0;JMP\n"
    src="(START)\n"+block("LIT")+block("ADD")+"(A3E_NEXT)\n@A3E_NEXT\n0;JMP\n(A3E_PUSH)\n@2816\nA=M\n0;JMP\n"
    out=compact(src);assert "A3E_PUSH_NEXT" in out and "A3E_LIT_DONE" not in out
    assert len(assemble(out)[0])<len(assemble(src)[0])
    src="(START)\n@A3E_LIT_DONE\nD=A\n"+block("LIT")+"(A3E_NEXT)\n@A3E_NEXT\n0;JMP\n(A3E_PUSH)\n@2816\nA=M\n0;JMP\n"
    assert "A3E_LIT_DONE" in compact(src)
if __name__=="__main__":
    test_compare();test_push();print("PASS private RAM compare chain and ATX3 tail, MMIO/label/write barriers")

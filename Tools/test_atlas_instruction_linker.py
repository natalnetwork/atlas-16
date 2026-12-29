"""Checked near references and explicit common far gates, actual CPU RTL."""
import struct,tempfile,subprocess,shutil,sys
from pathlib import Path
from atlas_instruction_linker import link
from atlas_instruction_image import verify_image
ROOT=Path(__file__).resolve().parents[1]
ADDR=25760 # fixture only, no physical allocation
COMMON="""@GO1
0;JMP
(FAIL)
@FAIL
0;JMP
(DONE)
@DONE
0;JMP
"""
PAGES=[
"""(P0)
@100
D=A
@20
M=D
@DONE
0;JMP
""",
"""(P1)
@101
D=A
@21
M=D
@GO2
0;JMP
""",
"""(P2)
@202
D=A
@22
M=D
@GO0
0;JMP
"""
]
GATES={"GO1":(1,"P1"),"GO2":(2,"P2"),"GO0":(0,"P0")}
def fails(c,p,g,addr=ADDR,fail="FAIL"):
    try:link(c,p,g,addr,fail)
    except ValueError:return
    raise AssertionError("invalid link accepted")
def main():
    image,meta,labels=link(COMMON,PAGES,GATES,ADDR,"FAIL")
    assert meta["published_pages"]==3
    assert len(image)==49152*2
    assert verify_image(image,meta,meta["image_sha256"])==meta
    assert labels["P0"]==[0,24576] and labels["P1"]==[1,24576]
    assert labels["P2"]==[2,24576]
    for gate in GATES:assert labels[gate][0] is None and labels[gate][1]<24576
    w=struct.unpack("<49152H",image)
    assert w[0]==labels["GO1"][1]
    assert w[24576]==100 and w[32768]==101 and w[40960]==202
    # Near references must not accidentally jump to the same logical
    # address in another page, nor allocate implicit RAM variables.
    fails(COMMON.replace("@GO1","@P1",1),PAGES,GATES)
    fails(COMMON,[PAGES[0],PAGES[1].replace("@GO2","@P2"),PAGES[2]],GATES)
    fails(COMMON,[PAGES[0],PAGES[1].replace("@GO2","@UNDEFINED"),PAGES[2]],GATES)
    fails(COMMON,[PAGES[0],PAGES[1].replace("(P1)","(P0)"),PAGES[2]],GATES)
    fails(COMMON,PAGES,{**GATES,"GO3":(3,"P2")})
    fails(COMMON,PAGES,{**GATES,"GO3":(0,"P2")})
    fails(COMMON,PAGES,{**GATES,"FAIL":(0,"P0")})
    fails(COMMON,PAGES,{**GATES,"GO3":(True,"P1")})
    fails(COMMON,PAGES,GATES,0)
    fails(COMMON,PAGES,GATES,25648) # canonical BANK_CTRL
    fails(COMMON,PAGES,GATES,ADDR,"P0")
    fails(COMMON,PAGES,{**GATES,1:(0,"P0")})
    fails(COMMON,PAGES,GATES,ADDR,[])
    fails(COMMON.replace("(FAIL)","(FAIL)\n(broken"),PAGES,GATES)
    fails(COMMON.replace("@DONE\n0;JMP","D=0"),PAGES,GATES)
    fails(COMMON,[PAGES[0]+"@0\n",*PAGES[1:]],GATES)
    fails(COMMON+"D=0\n"*24576+"@DONE\n0;JMP",PAGES,GATES)
    fails(COMMON,[PAGES[0]+"D=0\n"*8192+"@DONE\n0;JMP",*PAGES[1:]],GATES)
    # A distinct D-preserving linkage is required by existing OS tail
    # transfers. Explicit scratch is reserved by the candidate, not an
    # arbitrary RAM address in the production ABI.
    preserve_pages=[PAGES[0].replace("(P0)\n","(P0)\n@24\nM=D\n"),
                    PAGES[1],PAGES[2].replace("(P2)\n","(P2)\n@23\nM=D\n")]
    image,meta,labels=link(COMMON,preserve_pages,GATES,ADDR,"FAIL",preserve_d_scratch=9998)
    w=struct.unpack("<49152H",image)
    assert w[labels["GO1"][1]]==9998
    # Exact output is consumed by real synchronous ROM and Hack CPU.
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);rom=p/"linked.hex";rom.write_text("".join(f"{word:04x}\n" for word in w))
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vv=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        subprocess.run(cc+["-g2012","-s","tb_atlas_instruction_linker","-o",str(p/"tb"),
            str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/atlas_instruction_overlay.sv"),
            str(ROOT/"Hardware/tb_atlas_instruction_linker.sv")],check=True)
        subprocess.run(vv+[str(p/"tb"),f"+fixture={rom}",f"+done={labels['DONE'][1]}",f"+fail={labels['FAIL'][1]}"],check=True,timeout=120)
    print("PASS segment linker, exact logical labels and static gates, 18 rejected cases")
if __name__=="__main__":main()

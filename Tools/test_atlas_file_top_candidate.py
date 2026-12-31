"""Routing and trust-denial smoke test for source-only actual system top.

Synthetic code with a TEST-ONLY trust qualifier deliberately exercises
private ROM scope predicates. It is not an authenticated ROM or OS test.
"""
import argparse,subprocess,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from hackasm import first_pass,second_pass

def fixture():
    words=[0]*90112
    def at(offset,source):
        lines=source.splitlines()
        code=[int(w,2) for w in second_pass(lines,first_pass(lines))]
        words[offset:offset+len(code)]=code
    def setwords(entries):
        return "".join(f"@{v}\nD=A\n@{a}\nM=D\n" for a,v in entries)
    at(0,setwords([(3521,2),(3254,1),(3527,7),(3610,7),(3611,7),(3529,1),(2805,1),(9926,0),
                   (3526,6),(3525,12),(25760,5)])+"@24576\n0;JMP")
    # 0x66c8 reflected CRC capability; 0x66c1 AFSB status.
    code="@4369\nD=A\n@100\nM=D\n@26312\nD=M\n@107\nM=D\n@26305\nD=M\n@102\nM=D\n@24580\nD;JEQ\n@26312\nD=M\n@101\nM=D\n"
    # Exercise serial reflected CRC datapath through the real top:
    # request mode, 280 words, ready polling, final CRC and abort.
    code+=setwords([(26313,1),(111,1)])
    loop=24576+len(code.splitlines())
    code+=f"@26314\nD=M\n@1\nD=D&A\n@{loop}\nD;JEQ\n@111\nD=M\n@26315\nM=D\n@111\nMD=M+1\n@281\nD=D-A\n@{loop}\nD;JLT\n"
    wait_crc=24576+len(code.splitlines())
    code+=f"@26314\nD=M\n@4\nD=D&A\n@{wait_crc}\nD;JEQ\n@26316\nD=M\n@109\nM=D\n@26317\nD=M\n@110\nM=D\n@26313\nM=0\n"
    code+=setwords([(26304,1)]+[(26306,i+1) for i in range(282)])
    code+="@26309\nD=M\n@108\nM=D\n"+setwords([(26304,2)])
    wait=24576+len(code.splitlines())
    code+=f"@26305\nD=M\n@7\nD=D&A\n@5\nD=D-A\n@{wait}\nD;JNE\n"
    for i in range(62):
        code+="@26307\nM=0\n"
        wait=24576+len(code.splitlines())
        code+=f"@26305\nD=M\n@16\nD=D&A\n@{wait}\nD;JEQ\n@26308\nD=M\n@{200+i}\nM=D\n"
    code+=setwords([(26304,3)])+"@128\n0;JMP"
    at(24576+5*8192,code)
    at(128,setwords([(3526,9),(3525,17),(3640,3),(3653,2),(3654,1),(3659,0),(25760,7)])+"@27695\n0;JMP")
    # Exact pinned scope PC range: read valid, owner and epoch low/high.
    at(27695+7*8192,"".join(f"@{a}\nD=M\n@{b}\nM=D\n" for a,b in [(26320,103),(26321,104),(26326,105),(26327,106)])+"@27695\n0;JMP")
    return words

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--verilator",type=Path,required=True)
    p.add_argument("--enable",type=int,default=1);p.add_argument("--trust",type=int,default=1);p.add_argument("--bad",type=int,default=0);p.add_argument("--owner",type=int,default=7);p.add_argument("--revoke",type=int,default=0);p.add_argument("--h-half",type=int,default=7);p.add_argument("--stale",type=int,default=0);p.add_argument("--top-source",type=Path,default=ROOT/"Hardware/atlas16_top.sv")
    a=p.parse_args()
    import json,re
    profile=json.loads((ROOT/"Spec/atlas_file_native_scope_profile_v1.json").read_text())
    source=(ROOT/"Hardware/atlas16_top.sv").read_text()
    for name,value in profile["profile"].items():
        assert int(re.search(r"\."+name+r"\((\d+)\)",source)[1])==value["pc"],name
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);rom=path/"fixture.hex";rom.write_text("".join(f"{w:04x}\n" for w in fixture()))
        hw=ROOT/"Hardware";top="tb_atlas_file_top_candidate"
        subprocess.run([str(a.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module",top,
          f"-GENABLE={a.enable}",f"-GTRUST={a.trust}",f"-GBAD={a.bad}",f"-GEXPECTED_OWNER={a.owner}",f"-GREVOKE={a.revoke}",f"-GH_HALF={a.h_half}",f"-GSTALE={a.stale}","--Mdir",str(path/"obj"),"-j","4",
          "-I"+str(hw),"-y",str(hw),"-y",str(hw/"experimental"),str(hw/(top+".sv")),str(a.top_source.resolve()),
          str(hw/"atlas_file_guest_mmio.sv")],check=True,timeout=300)
        subprocess.run([str(path/"obj"/("V"+top)),f"+fixture={rom}"],check=True,timeout=180)
if __name__=="__main__":main()

"""Actual synchronous Hack CPU and isolated instruction-overlay RTL."""
from pathlib import Path
import tempfile,subprocess,shutil,sys,struct
from atlas_instruction_image import pack_image,verify_image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from hackasm import first_pass,second_pass

def code(source):
    lines=source.splitlines()
    return [int(w,2) for w in second_pass(lines,first_pass(lines))]

def fixture():
    # Physical words contain an address-dependent deterministic pattern;
    # every word, including unused tail, is subject to exact readback.
    words=[((i*73)^0xa5a5)&65535 for i in range(57344)]
    def at(offset,source):
        w=code(source);words[offset:offset+len(w)]=w
    at(0,"@1\nD=A\n@25760\nM=D\n@24576\n0;JMP")
    at(0x20,"@2\nD=A\n@25760\nM=D\n@24576\n0;JMP")
    at(0x40,"@3\nD=A\n@25760\nM=D\n@4\nD=A\n@25760\nM=D\nD=-1\n@25760\nM=D\nD=M\n@30\nM=D\n@24576\n0;JMP")
    at(0x60,"@25760\nM=0\n@24576\n0;JMP")
    at(0x100,"@3\nD=A\n@25760\nM=D\nD=M\n@31\nM=D\n@32\nM=M+1\n@25717\nM=1")
    at(0x200,"@40\nD=M\n@512\nD;JEQ\n@3\nD=A\n@25760\nM=D\n@32767\n0;JMP")
    words[57343]=0x5a5a
    for page,mark,where,ret in [(0,100,16,512),(1,101,17,32),(2,202,18,64),(3,303,19,96)]:
        src=f"@{mark}\nD=A\n@{where}\nM=D\n"
        if page==3:src+="@25760\nM=0\n"
        src+=f"@{ret}\n0;JMP"
        at(0x6000+page*8192,src)
    return words

def main():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);rom=p/"fixture.hex"
        words=fixture()
        raw=struct.pack("<57344H",*words)
        image,manifest=pack_image(raw[:65536],[raw[i:i+16384] for i in range(65536,len(raw),16384)])
        assert image==raw and verify_image(image,manifest,manifest["image_sha256"])==manifest
        rom.write_text("".join(f"{w:04x}\n" for w in struct.unpack("<57344H",image)))
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vv=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        subprocess.run(cc+["-g2012","-s","tb_atlas_instruction_overlay","-o",str(p/"tb"),
            str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/atlas_instruction_overlay.sv"),
            str(ROOT/"Hardware/tb_atlas_instruction_overlay.sv")],check=True)
        subprocess.run(vv+[str(p/"tb"),f"+fixture={rom}"],check=True,timeout=180)
if __name__=="__main__":main()

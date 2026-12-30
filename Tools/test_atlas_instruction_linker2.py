"""Checked IR2 far gates against exact eight-bank synchronous CPU RTL."""
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
from atlas_instruction_image import verify_image
from atlas_instruction_linker import link
from test_atlas_instruction_linker import COMMON as OLD_COMMON, PAGES as OLD_PAGES, GATES as OLD_GATES, ADDR

ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    checks=negative=0
    def ck(ok,msg):
        nonlocal checks
        assert ok,msg
        checks+=1
    common="@12345\nD=A\n@GO7\n0;JMP\n(FAIL)\n@FAIL\n0;JMP\n(DONE)\n@DONE\n0;JMP\n"
    pages=[f"(P{i})\n@{50+i}\nM=D\n@{100+i}\nD=A\n@{40+i}\nM=D\n@"+(f"GO{i-1}" if i else "DONE")+"\n0;JMP\n" for i in range(8)]
    gates={f"GO{i}":(i,f"P{i}") for i in range(8)}
    def rejects(c,p,g,**kwargs):
        nonlocal negative
        try:link(c,p,g,ADDR,"FAIL",**kwargs)
        except ValueError:negative+=1;return
        raise AssertionError("invalid link accepted")
    # Exact baseline pin produced by pre-IR2 linker.
    a,m,l=link(OLD_COMMON,OLD_PAGES,OLD_GATES,ADDR,"FAIL")
    ck(sha(a)=="6e26f42581c08774d2a1fa52ad082c9d843132a0a7fae8c42a77577effb490f0","legacy image")
    ck(sha((json.dumps(m,indent=2,sort_keys=True)+"\n").encode())=="89b1aaa56364c3731169bf63ee84eae3ba49c8970cca085271b00cb589f4822f","legacy manifest")
    ck(sha(json.dumps(l,sort_keys=True).encode())=="eea12fbc58d65349b17e70545ead37271358116fb96d6a6527d83c88e69e9234","legacy labels")
    ck(link(OLD_COMMON,OLD_PAGES,OLD_GATES,ADDR,"FAIL",profile=4)==(a,m,l),"explicit same legacy")
    rejects(common,pages,gates)
    for profile in (True,False,3,7,9,8.0,"8",None):rejects(common,pages,gates,profile=profile)
    rejects(common,pages+[pages[0]],gates,profile=8)
    rejects(common,pages,dict(gates,GO8=(8,"P7")),profile=8)
    rejects(common,pages,dict(gates,GOX=(True,"P1")),profile=8)
    rejects(common,pages,dict(gates,GOX=(7,"P6")),profile=8)
    rejects(common,pages,dict(gates,GOX=(7,"MISSING")),profile=8)
    rejects(common.replace("@GO7","@P7"),pages,gates,profile=8)
    rejects(common,pages[:-1]+[pages[-1].replace("@GO6","@P6")],gates,profile=8)
    rejects(common,pages[:-1]+[pages[-1].replace("(P7)","(P6)")],gates,profile=8)
    rejects(common,pages[:-1]+[pages[-1].replace("@GO6","@UNDEFINED")],gates,profile=8)
    rejects(common,pages[:-1]+[pages[-1]+"@0\n"],gates,profile=8)
    rejects(common,pages[:-1]+[pages[-1].replace("@57","@9998")],gates,profile=8,preserve_d_scratch=9998)
    rejects(common+"D=0\n"*24576+"@DONE\n0;JMP",pages,gates,profile=8)
    # The same eight gates exactly fit when enough common space exists, and
    # fail when all eight extra stubs cannot fit; never truncate common ROM.
    rejects(common+"D=0\n"*24500+"@DONE\n0;JMP",pages,gates,profile=8,preserve_d_scratch=9998)
    # Every legal IR2 count, with both ordinary (clobber-D) and
    # foreground D-preserving gates, has the same logical addresses.
    for count in range(1,9):
        start=common.replace("@GO7",f"@GO{count-1}")
        for scratch in (None,9998):
            b,meta,labels=link(start,pages[:count],{f"GO{i}":gates[f"GO{i}"] for i in range(count)},
                               ADDR,"FAIL",profile=8,preserve_d_scratch=scratch)
            ck(len(b)==2*(24576+8192*count) and meta["format"]=="ATLAS-IR2","link extent")
            ck(verify_image(b,meta,sha(b),profile=8)==meta,"canonical linked image")
            ww=struct.unpack(f"<{len(b)//2}H",b)
            final_gate=labels[f"GO{count-1}"][1]
            ck(ww[final_gate+(2 if scratch is not None else 0)]==count-1,"unmasked page literal")
    image,m,l=link(common,pages,gates,ADDR,"FAIL",profile=8,preserve_d_scratch=9998)
    ck(len(image)==180224 and m["format"]=="ATLAS-IR2" and m["published_pages"]==8,"wide linked image")
    ck(verify_image(image,m,sha(image),profile=8)==m,"verified exact image")
    w=struct.unpack("<90112H",image)
    for i in range(8):
        ck(l[f"P{i}"]==[i,24576],"logical entry unchanged")
        gate=l[f"GO{i}"]
        ck(gate[0] is None and gate[1]<24576 and w[gate[1]]==9998,"common preserve-D gate")
        ck(w[gate[1]+2]==i and w[gate[1]+7]==i,"full literal page selection/readback")
        ck(w[24576+i*8192]==50+i,"physical placement distinct")
    ck(w[2]==l["GO7"][1],"start targets high gate")
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);rom=p/"linked.hex";rom.write_text("".join(f"{word:04x}\n" for word in w))
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vv=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        subprocess.run(cc+["-g2012","-s","tb_atlas_instruction_linker8","-o",str(p/"tb"),
            str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/atlas_instruction_overlay.sv"),
            str(ROOT/"Hardware/tb_atlas_instruction_linker8.sv")],check=True)
        subprocess.run(vv+[str(p/"tb"),f"+fixture={rom}",f"+done={l['DONE'][1]}",f"+fail={l['FAIL'][1]}"],check=True,timeout=180)
    print(f"PASS IR2 linker {checks} checks, {negative} rejected cases; legacy link hashes pinned")
if __name__=="__main__":main()

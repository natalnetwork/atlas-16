"""Exact observed event/byte hash on host x86 and emulated ARMv7 Cortex-A9."""
import argparse,subprocess,tempfile,json,os
from pathlib import Path
from atlas_writer_odf import encode_awd,Document,Paragraph,Text,Style
from build_atlas_writer_odf_example import example
from test_atlas_writer_odf import document
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--cc",required=True,type=Path);p.add_argument("--qemu",required=True,type=Path);p.add_argument("--report",type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=ROOT/"Software/tools";base=["-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic","-I"+str(src),
          str(src/"atlas_awd_reader.c"),str(ROOT/"Tools/atlas_awd_reader_arm_fixture.c")]
        subprocess.run(["cc",*base,"-o",str(d/"host")],check=True)
        subprocess.run([str(a.cc.resolve()),"-static","-mcpu=cortex-a9","-mfloat-abi=hard",*base,"-o",str(d/"arm")],check=True)
        raw=encode_awd(document());cases={"test":raw,"example":encode_awd(example()),"text":encode_awd(Document(paragraphs=(Paragraph(items=(Text(Style("FreeMono",20),"ÄÖÜ\tDaten"),)),))),
             "empty":encode_awd(Document()),"truncated":raw[:-1],"trailing":raw+b"x","bad-magic":b"xxxx"+raw[4:]}
        out={}
        for name,value in cases.items():
            f=d/(name+".awd");f.write_bytes(value)
            x=subprocess.check_output([str(d/"host"),str(f)],text=True)
            y=subprocess.check_output([str(a.qemu.resolve()),"-cpu","cortex-a9",str(d/"arm"),str(f)],text=True)
            assert x==y,(name,x,y)
            assert x.startswith("rc=0")== (name in ("test","example","text","empty"))
            if not x.startswith("rc=0"):assert "events=0" in x
            out[name]=x.strip();print("PASS",name,x.strip())
        if a.report:a.report.write_text(json.dumps({"scope":"ARMv7 QEMU userspace structural reader, not physical HPS","cases":out},indent=2)+"\n")
if __name__=="__main__":main()

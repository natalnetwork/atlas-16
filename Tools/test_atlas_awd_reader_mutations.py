"""Compiling C AWD1 structural-reader defects; negative cases only on local buffers."""
import subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    s=(ROOT/"Software/tools/atlas_awd_reader.c").read_text()
    cases={
      "magic":('memcmp(h,"AWD1",4)||',''),
      "tab-duplicate":("if(t<=previous||t>=pagew)","if(t<previous||t>=pagew)"),
      "utf8-control":("if(!allowed(u))return false;","if(false&&!allowed(u))return false;"),
      "adjacent-runs":("if(prev_text&&font==prev_font&&size==prev_size&&flags==prev_flags)","if(false&&prev_text&&font==prev_font&&size==prev_size&&flags==prev_flags)"),
      "png-crc":("if(crc32_png(typ,(size_t)len+4)!=be32(d+len))return false;","if(false&&crc32_png(typ,(size_t)len+4)!=be32(d+len))return false;"),
      "pixel-dimensions":("||w>2048||h>2048",""),
      "jpeg-magic":("if(n<16||p[0]!=0xff||p[1]!=0xd8)","if(n<16)"),
      "picture-width":("||w>pagew",""),
      "trailing":("if(r.pos!=length)","if(false&&r.pos!=length)"),
      "partial-visitor":("int rc=atlas_awd_validate(data,length,info,where);","int rc=scan(data,length,visit,context,info,where);")
    }
    with tempfile.TemporaryDirectory() as td:
        for name,(before,after) in cases.items():
            assert s.count(before)==1,(name,s.count(before))
            p=Path(td)/(name+".c");p.write_text(s.replace(before,after,1))
            r=subprocess.run(["python",str(ROOT/"Tools/test_atlas_awd_reader.py"),"--source",str(p)],capture_output=True,text=True,timeout=60)
            assert r.returncode and "AssertionError" in r.stderr and "error:" not in r.stderr,(name,r.stdout,r.stderr)
            print("REJECT",name)
    print(f"PASS {len(cases)} compiling AWD1 reader defects rejected")
if __name__=="__main__":main()

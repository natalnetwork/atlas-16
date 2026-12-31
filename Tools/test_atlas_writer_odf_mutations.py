"""Compiling Python AWD/ODF safety and losslessness mutations."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    s=(ROOT/"Tools/atlas_writer_odf.py").read_text()
    cases={
      "allow-dtd":(r'    require(not re.search(r"<!\s*(DOCTYPE|ENTITY)",s,re.I),"XML DTD/entities forbidden")','    pass'),
      "zip-duplicate":(' and name not in data,"unsafe or duplicate ODT path")',',"unsafe or duplicate ODT path")'),
      "drop-style-property":('        unsupported("unsupported visible property: "+str(name or k)+"="+v)','        pass'),
      "drop-inline-object":('            else:unsupported("unsupported inline object: "+c.tag)','            else:pass'),
      "allow-unmanifested":('            require(name in paths,"unmanifested package member")','            pass'),
      "allow-script":('                require(not len(n) and not (n.text or "").strip(),"scripts forbidden")','                pass'),
      "master-page-break":('            if get(e,"style:master-page-name"):unsupported("explicit master-page change/page break")','            if get(e,"style:master-page-name"):master=get(e,"style:master-page-name")'),
      "mime-mismatch":('        require(mime==expect or (fmt=="BMP" and mime=="image/x-ms-bmp"),"declared raster MIME mismatch")','        pass'),
      "illegal-image-dimensions":('require(0<im.width<=2048 and 0<im.height<=2048,"image dimensions exceed 2048")','require(im.width>0 and im.height>0,"image dimensions")'),
      "drop-attribute":('    if unknown:unsupported("unsupported attributes on "+e.tag+": "+", ".join(sorted(unknown)))','    pass'),
      "ignore-script-coverage":('    if any(not any(lo<=ord(ch)<=hi for lo,hi in TEXT_RANGES) for ch in text):','    if False and any(not any(lo<=ord(ch)<=hi for lo,hi in TEXT_RANGES) for ch in text):'),
    }
    cmd=["python","-u",str(ROOT/"Tools/test_atlas_writer_odf.py")]
    with tempfile.TemporaryDirectory() as td:
        for name,(before,after) in cases.items():
            assert s.count(before)==1,(name,s.count(before))
            p=Path(td)/(name+".py");p.write_text(s.replace(before,after,1))
            compile(p.read_text(),str(p),"exec")
            r=subprocess.run(cmd,env=dict(os.environ,ATLAS_WRITER_ODF_SOURCE=str(p)),capture_output=True,text=True,timeout=60)
            assert r.returncode and "AssertionError" in r.stderr,(name,r.stdout,r.stderr)
            print("REJECT",name)
    print(f"PASS {len(cases)} executing faulty variants rejected")
if __name__=="__main__":main()

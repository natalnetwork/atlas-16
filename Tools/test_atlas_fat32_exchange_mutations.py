"""Reject executable FAT32 reference-code negative mutations."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 "mirror":("if b[x:x+n]!=b[y:y+n]:","if False and b[x:x+n]!=b[y:y+n]:"),
 "bad-allocation":("if v!=0:continue","if v not in (0,BAD):continue"),
 "crosslink":("if any(c0 in self._owned for c0 in chain):","if False and any(c0 in self._owned for c0 in chain):"),
 "orphan":("if v not in (0,BAD) and c not in self._owned:","if False and v not in (0,BAD) and c not in self._owned:"),
 "blocked-sector":("if lba in blocked:error(code","if False and lba in blocked:error(code"),
 "readonly":("if old is not None and old.attributes&1:","if False and old is not None and old.attributes&1:"),
 "explicit-replace":("if old is not None and not replace:","if False and old is not None and not replace:"),
}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mtools",required=True,type=Path);p.add_argument("--dosfstools",required=True,type=Path);a=p.parse_args()
    src=(ROOT/"Software/tools/atlas_fat32_exchange.py").read_text()
    with tempfile.TemporaryDirectory() as td:
        for name,(before,after) in MUTANTS.items():
            assert src.count(before)==1,name
            path=Path(td)/(name+".py");path.write_text(src.replace(before,after,1))
            env=os.environ.copy();env["ATLAS_FAT32_SOURCE"]=str(path)
            r=subprocess.run([sys.executable,str(ROOT/"Tools/test_atlas_fat32_exchange.py"),"--mtools",str(a.mtools.resolve()),"--dosfstools",str(a.dosfstools.resolve())],env=env,capture_output=True,text=True,timeout=120)
            assert r.returncode!=0 and "AssertionError" in r.stderr and "SyntaxError" not in r.stderr,(name,r.stdout[-2000:],r.stderr[-2000:])
            print("REJECT",name,flush=True)
    print("PASS 7 executable negative variants rejected")
if __name__=="__main__":main()

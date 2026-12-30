"""Reject semantic host-stage mutations using actual native guest tests."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(base,candidate,vectors):
    src=candidate.read_text()
    mutants={
        "omit-entry-readback":("!AtlasNativeStageAPI.checkStageRecord(this.page(218),s.records[s.next],s.next)","false"),
        "omit-final-bank-checks":("!AtlasNativeStageAPI.checkStageRecords(this.page(218),s.records)","false"),
        "omit-generation-check":("return s.lease.every((v,i)=>this.mem[3250+i]===v);","return true;"),
        "omit-lookup-revocation":("if(pc===2267){this.#nativeDrop();h.beginLookup","if(pc===2267){h.beginLookup"),
    }
    script=ROOT/"Software/simulator/test_dos1f3_native_stage.cjs"
    with tempfile.TemporaryDirectory() as tmp:
        for name,(a,b) in mutants.items():
            assert a in src,name
            out=Path(tmp)/"candidate.html";out.write_text(src.replace(a,b))
            p=subprocess.run(["node",str(script),str(base),str(out),str(vectors)],capture_output=True,text=True,timeout=180)
            assert p.returncode!=0 and "AssertionError" in p.stderr,(name,p.returncode,p.stdout[-1000:],p.stderr[-1000:])
            print("REJECT",name,p.stderr.splitlines()[0],flush=True)
    print("PASS 4 actual native guest host-stage semantic mutants rejected")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);p.add_argument('vectors',type=Path);a=p.parse_args();main(a.base,a.candidate,a.vectors)

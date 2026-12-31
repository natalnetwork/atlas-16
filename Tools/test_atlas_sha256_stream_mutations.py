#!/usr/bin/env python3
"""Reject independently compiled defects in the SHA stream candidate."""
import argparse,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verilator",required=True,type=pathlib.Path)
    opt=p.parse_args()
    source=(ROOT/"Hardware/atlas_sha256_stream.sv").read_text()
    mutations=[
        ("swap bytes","<=word_data[7:0];","<=word_data[15:8];"),
        ("omit bit-length multiplication","{38'b0,total,3'b0}","{41'b0,total}"),
        ("padding boundary","(used<=6'd55)","(used<=6'd56)"),
        ("wrong single-byte keep","word_keep==2'b01&&remaining==23'd1","word_keep==2'b01&&remaining>=23'd1"),
        ("allow excess length","length>23'd4194304","length>23'd4194305"),
        ("early finish","||received!=total",""),
        ("no digest secrecy","digest_valid?chain:256'b0","chain"),
        ("no fault scrub","kind<=MESSAGE;\n            chain<=0;","kind<=MESSAGE;\n            chain<=chain;"),
    ]
    with tempfile.TemporaryDirectory() as td:
        path=pathlib.Path(td)/"candidate.sv"
        for name,old,new in mutations:
            assert source.count(old)==1,(name,source.count(old))
            path.write_text(source.replace(old,new,1))
            proc=subprocess.run([sys.executable,str(ROOT/"Tools/test_atlas_sha256_stream.py"),"--verilator",str(opt.verilator.resolve()),"--source",str(path),"--quick"],capture_output=True,text=True,timeout=240)
            out=proc.stdout+proc.stderr
            if proc.returncode==0 or "Assertion failed" not in out:
                raise RuntimeError(f"mutation {name} did not fail as executing RTL:\n{out[-1800:]}")
            reason=next(x for x in out.splitlines() if "Assertion failed" in x)
            print("REJECTED",name,reason,flush=True)
    print(f"PASS {len(mutations)} compiled, executing SHA stream mutations")
if __name__=="__main__":
    main()

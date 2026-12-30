"""Enforce exact paired native guest instruction counts through existing SDK tests."""
import argparse,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("baseline",type=Path);a.add_argument("candidate",type=Path);a.add_argument("disk",type=Path);opt=a.parse_args()
    ledger=json.loads((ROOT/"Spec/atlas_dos_media_cycles_v1.json").read_text())
    for item in ledger['secondary_native_regressions']:
        for html in (opt.baseline,opt.candidate):
            p=subprocess.run(["node",str(ROOT/"Software/simulator"/item["script"]),str(html),str(opt.disk),*item["args"]],text=True,capture_output=True,timeout=60)
            assert p.returncode==0,(item["script"],p.stderr)
            actual=re.findall(r"cycles=(\d+)",p.stdout)
            assert actual==[str(item["cycles"])],(item["script"],actual)
            print(p.stdout.strip())
    print("PASS exact paired Writer and BASIC budgets")
if __name__=="__main__":main()

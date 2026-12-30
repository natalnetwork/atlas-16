"""Reproduce ordinary workload cycle budget for the isolated recheck build."""
import argparse,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(base,candidate,disk):
    ledger=json.loads((ROOT/'Spec/atlas_dos_native_lookup_recheck_cycles_v1.json').read_text())
    for item in ledger['secondary_native_regressions']:
        for html,k in ((base,'baseline'),(candidate,'recheck')):
            p=subprocess.run(['node',str(ROOT/'Software/simulator'/item['script']),str(html),str(disk),*item['args']],capture_output=True,text=True,timeout=100)
            assert p.returncode==0,(item['script'],p.stderr)
            assert re.findall(r'cycles=(\d+)',p.stdout)==[str(item[k])],(item['script'],k,p.stdout)
            print(p.stdout.strip())
    print('PASS exact paired ordinary Writer/BASIC workloads')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);p.add_argument('disk',type=Path);a=p.parse_args();main(a.base,a.candidate,a.disk)

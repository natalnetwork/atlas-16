"""Reproduce the two actual native non-opt-in guest workload budgets."""
import argparse,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(base,candidate,disk,profile=4):
    x=json.loads((ROOT/'Spec/atlas_dos_native_check_cycles_v1.json').read_text())
    for item in x['secondary_native_regressions']:
        for html,key in ((base,'checkedCycles' if profile==8 else 'stageCycles'),(candidate,'checkedCycles')):
            p=subprocess.run(['node',str(ROOT/'Software/simulator'/item['script']),str(html),str(disk),*item['args']],capture_output=True,text=True,timeout=90)
            assert p.returncode==0,(item['script'],p.stderr)
            assert re.findall(r'cycles=(\d+)',p.stdout)==[str(item[key])],(item['script'],key,p.stdout)
            print(p.stdout.strip())
    print('PASS exact paired Writer and BASIC workloads, deltas explicitly budgeted')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);p.add_argument('disk',type=Path);p.add_argument('--profile',type=int,choices=(4,8),default=4);a=p.parse_args();main(a.base,a.candidate,a.disk,a.profile)

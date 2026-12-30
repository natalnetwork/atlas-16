"""Reproduce exact ordinary Writer/BASIC budgets of both isolated profiles."""
import argparse,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(base,phase,gfx,combined,disk):
    ledger=json.loads((ROOT/'Spec/atlas_basic_dos_phase_cycles_v1.json').read_text())
    for item in ledger['secondary_native_regressions']:
        for h,k in ((base,'baseline'),(phase,'phase'),(gfx,'gfxBaseline'),(combined,'combined')):
            p=subprocess.run(['node',str(ROOT/'Software/simulator'/item['script']),str(h),str(disk),*item['args']],capture_output=True,text=True,timeout=100)
            assert p.returncode==0,(item['script'],p.stderr)
            assert re.findall(r'cycles=(\d+)',p.stdout)==[str(item[k])],(item['script'],k,p.stdout);print(p.stdout.strip())
    print('PASS exact paired normal workloads for base and combined profiles')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('phase',type=Path);p.add_argument('gfx',type=Path);p.add_argument('combined',type=Path);p.add_argument('disk',type=Path);a=p.parse_args();main(a.base,a.phase,a.gfx,a.combined,a.disk)

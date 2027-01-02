"""Reject compiling weakened mutual exclusion in combined restore/save."""
import argparse,subprocess,sys
from pathlib import Path
from atlas_atx3_banked import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument('--state',type=Path,required=True);p.add_argument('--iverilog-root',type=Path,required=True);a=p.parse_args()
    for m in ('drop-freeze-import','drop-import-freeze'):
        q=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_native_office_restore.py'),'--combined','--profile','db','--state',str(a.state),'--iverilog-root',str(a.iverilog_root),'--mutation',m],capture_output=True,text=True,timeout=360)
        assert q.returncode and 'FATAL:' in q.stdout,(m,q.stdout,q.stderr)
        print('PASS compiling combined gate mutation rejected:',m)
if __name__=='__main__':main()

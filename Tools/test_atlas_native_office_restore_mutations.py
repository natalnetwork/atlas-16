"""Reject compiling weakened isolated native restore via actual CPU/bridge."""
import argparse,subprocess,sys
from pathlib import Path
from atlas_atx3_banked import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument('--state',type=Path,required=True);p.add_argument('--iverilog-root',type=Path,required=True);a=p.parse_args()
    for m in ('drop-length','drop-scratch','drop-restore-branch'):
        q=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_native_office_restore.py'),'--profile','db','--state',str(a.state),'--iverilog-root',str(a.iverilog_root),'--mutation',m],capture_output=True,text=True,timeout=360)
        assert q.returncode and 'FATAL:' in q.stdout,(m,q.stdout,q.stderr)
        print('PASS compiling native restore mutation rejected:',m)
if __name__=='__main__':main()

"""Reject compiling weakened frozen sender by actual CPU/bridge execution."""
import argparse,subprocess,sys
from pathlib import Path
from atlas_atx3_banked import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',type=Path,required=True);a=p.parse_args()
    for m in ('drop-load','drop-event','drop-thaw','drop-stale','drop-handoff','drop-shape'):
        q=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_native_office_frozen_sender.py'),'--profile','db','--iverilog-root',str(a.iverilog_root),'--mutation',m],capture_output=True,text=True,timeout=360)
        assert q.returncode and 'FATAL:' in q.stdout,(m,q.stdout,q.stderr)
        print('PASS compiling frozen sender mutation rejected:',m)
if __name__=='__main__':main()

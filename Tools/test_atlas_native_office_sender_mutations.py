"""Reject compiling weakened sender gates using the real RTL fixture."""
import argparse,subprocess,sys
from pathlib import Path
from atlas_atx3_banked import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument('--dump',type=Path,required=True);p.add_argument('--iverilog-root',type=Path,required=True);a=p.parse_args()
    for m in ('drop-owner','drop-epoch','drop-post','drop-ack-offset'):
        q=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_native_office_sender.py'),'--profile','sheet','--dump',str(a.dump),'--iverilog-root',str(a.iverilog_root),'--mutation',m],capture_output=True,text=True,timeout=180)
        assert q.returncode and 'FATAL:' in q.stdout,(m,q.stdout,q.stderr)
        print('PASS compiling sender mutation rejected:',m)
if __name__=='__main__':main()

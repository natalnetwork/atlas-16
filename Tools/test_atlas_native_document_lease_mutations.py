"""Reject independently linked faulty native lease implementations."""
import argparse,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);a=p.parse_args()
 mutations=('drop-carry','drop-ack-version','early-return','drop-scrub-readback','drop-revoke')
 for fault in mutations:
  r=subprocess.run(['python',str(ROOT/'Tools/test_atlas_native_document_lease.py'),'--font',str(a.font.resolve()),'--mutation',fault],capture_output=True,text=True,timeout=120)
  if not r.returncode or 'AssertionError' not in r.stderr or 'drift' in r.stderr or 'anchor' in r.stderr:raise AssertionError((fault,r.returncode,r.stdout,r.stderr))
  print('REJECT',fault,r.stderr.splitlines()[-1],flush=True)
 print('PASS',len(mutations),'independently linked native lease mutations')
if __name__=='__main__':main()

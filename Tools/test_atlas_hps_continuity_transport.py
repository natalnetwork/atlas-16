#!/usr/bin/env python3
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DRIVER=ROOT/'Software/driver';SRC=DRIVER/'atlas_hps_transport_core.c';TEST=ROOT/'Tools/test_atlas_hps_continuity_transport.c'
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  def run(src,name,good):
   exe=d/name;subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(DRIVER),str(TEST),str(src),str(DRIVER/'atlas_hps_continuity_policy.c'),'-o',str(exe)],check=True);r=subprocess.run([str(exe)],capture_output=True,text=True,timeout=15)
   if good:assert r.returncode==0 and 'PASS' in r.stdout,(r.stdout,r.stderr);print(r.stdout.strip())
   else:assert r.returncode==1 and 'FAIL' in r.stderr,(name,r.stdout,r.stderr);print('REJECT',name)
  run(SRC,'baseline',True)
  if a.mutations:
   s=SRC.read_text()
   for name,before,after in [
    ('omit-guard-probe','if(c->continuity&&atlas_continuity_probe(c->continuity)!=ATLAS_KIO_OK)return 0;',''),
    ('raw-arm-allowlist','write?range(word,4,9):','write?(range(word,4,9)||word==22):'),
    ('unarmed-data-access','if(c->continuity&&!c->continuity->arm_issued&&w->port>=ATLAS_KIO_AFSB)return ATLAS_KIO_DENIED;',''),
    ('omit-manager-intercept','if(c->continuity&&write&&w->port==ATLAS_KIO_AFSM&&w->word==9&&(value&255u)==3u)','if(0)'),
    ('ignore-arm-error','if(arm!=ATLAS_KIO_OK)return arm;','(void)arm;'),
   ]:
    assert s.count(before)==1,(name,before,s.count(before));f=d/(name+'.c');f.write_text(s.replace(before,after,1));run(f,name,False)
   print('PASS 5 compiled v4 protected-dispatch defects rejected')
if __name__=='__main__':main()

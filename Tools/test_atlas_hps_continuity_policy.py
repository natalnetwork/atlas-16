#!/usr/bin/env python3
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DRIVER=ROOT/'Software/driver';SRC=DRIVER/'atlas_hps_continuity_policy.c';TEST=ROOT/'Tools/test_atlas_hps_continuity_policy.c'
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  def run(src,name,good):
   exe=d/name;subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(DRIVER),str(TEST),str(src),'-o',str(exe)],check=True);r=subprocess.run([str(exe)],capture_output=True,text=True,timeout=15)
   if good:assert r.returncode==0 and 'PASS' in r.stdout,(r.stdout,r.stderr);print(r.stdout.strip())
   else:assert r.returncode==1 and 'FAIL' in r.stderr,(name,r.stdout,r.stderr);print('REJECT',name)
  run(SRC,'baseline',True)
  if a.mutations:
   s=SRC.read_text()
   for name,before,after in [
    ('accept-invalid-status','default:return -1;','default:return 4;'),
    ('ignore-rollback','rank<c->rank','0'),
    ('ignore-abi','version!=c->profile','(version!=3&&version!=c->profile)'),
    ('accept-cross-profile','version!=c->profile','(version!=4&&version!=5)'),
    ('accept-unsupported-profile','profile!=4&&profile!=5','profile!=4&&profile!=5&&profile!=6'),
    ('ignore-marker','marker!=0x34474643u','0'),
    ('ignore-receipt','memcmp(&s.receipt,&c->receipt,sizeof c->receipt)','0'),
    ('no-ready-check','c->status!=0x31fu','((void)c,0)'),
    ('no-sequence-check','seq!=(command>>8)','0'),
    ('rebind-after-fence','c->phase!=C_NEW||',''),
    ('no-post-verify','if(!sample(c)||c->status!=0x1bfu)','if(0)'),
   ]:
    assert s.count(before)==1,(name,before,s.count(before));f=d/(name+'.c');f.write_text(s.replace(before,after,1));run(f,name,False)
   print('PASS 11 compiled continuity-policy defects rejected')
if __name__=='__main__':main()

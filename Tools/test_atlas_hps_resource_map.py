"""Compile QMR1 kernel-side validation and independently reject defects."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DRIVER=ROOT/'Software/driver';SRC=DRIVER/'atlas_hps_resource_map.c';TEST=ROOT/'Tools/test_atlas_hps_resource_map.c'
def run(source,exe,sanitize=False):
 flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic']
 if sanitize:flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
 subprocess.run(['cc',*flags,'-I',str(DRIVER),str(TEST),str(source),'-lcrypto','-o',str(exe)],check=True)
 return subprocess.run([str(exe)],capture_output=True,text=True,timeout=20)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);r=run(SRC,d/'base',True);assert r.returncode==0,r.stderr;print(r.stdout.strip())
  if not a.mutations:return
  src=SRC.read_text();cases=[
   ('skip-hash','memcmp(digest,expected_sha,32)||',''),
   ('skip-container-base','le32(map+8)!=0xff200000u||',''),
   ('skip-container-span','le32(map+12)!=0x200000u||',''),
   ('skip-inventory-digest','||zero(map+96,32)',''),
   ('skip-shell-digest','||zero(map+128,32)',''),
   ('skip-canonical-port','le32(p)!=i+1||',''),
   ('skip-relative','le32(p+4)!=offsets[i]||',''),
   ('skip-physical','le32(p+8)!=0xff200000u+offsets[i]||',''),
   ('skip-span','||le32(p+12)!=spans[i]',''),
   ('wrong-resource-base','r->base!=0xff200000u+offsets[j]||',''),
   ('wrong-resource-span','||r->span!=spans[j]',''),
  ]
  for name,old,new in cases:
   assert src.count(old)==1,(name,src.count(old));f=d/(name+'.c');f.write_text(src.replace(old,new,1));r=run(f,d/name)
   assert r.returncode==1 and 'FAIL ' in r.stderr,(name,r.returncode,r.stdout,r.stderr);print('REJECT',name)
  print('PASS',len(cases),'compiled map/resource defects rejected')
if __name__=='__main__':main()

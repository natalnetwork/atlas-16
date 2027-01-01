"""Compile defects in exact source and retained intent export routing."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES={
 'source-failure-as-success':('!=FWR_OK)goto done;','!=FWR_OK&&0)goto done;'),
 'wrong-source-digest':('EVP_Digest(buf,n,out->digest','EVP_Digest(buf,n?n-1:0,out->digest'),
 'wrong-source-length':('old_n,buf,n,journal','old_n,buf,n?n-1:0,journal'),
 'wrong-old-length':('dest_name,old,old_n,buf','dest_name,old,((void)old_n,0),buf'),
 'pretend-destination-success':('out->phase=code==AVX_OK?AVI_COMPLETE:AVI_DEST_FAILED;','out->phase=((void)code,AVI_COMPLETE);'),
}
def main():
 src=(ROOT/'Software/tools/atlas_vfat_intent_export.c').read_text()
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after) in CASES.items():
   assert src.count(before)==1,(name,src.count(before));p=Path(td)/(name+'.c');p.write_text(src.replace(before,after,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_vfat_intent_export.py'),'--source',str(p)],capture_output=True,text=True,timeout=60)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name)
 print('PASS',len(CASES),'compiled export routing defects rejected')
if __name__=='__main__':main()

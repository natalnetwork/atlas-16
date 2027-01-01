"""Reject compiling digest-only inspection defects by behavior."""
import subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES={
 'old-length-only':('!CRYPTO_memcmp(digest,e->old.digest,32)','((void)CRYPTO_memcmp(digest,e->old.digest,32),1)'),
 'new-length-only':('!CRYPTO_memcmp(digest,e->new_content.digest,32)','((void)CRYPTO_memcmp(digest,e->new_content.digest,32),1)'),
 'old-check-new':('digest,e->old.digest,32','digest,e->new_content.digest,32'),
 'new-check-old':('digest,e->new_content.digest,32','digest,e->old.digest,32'),
 'ignore-zero-size':('if(n!=e->old.size&&n!=e->new_content.size)','if(!n||(n!=e->old.size&&n!=e->new_content.size))'),
 'truncated-hash':('EVP_Digest(buf,n,digest','EVP_Digest(buf,n?n-1:0,digest'),
 'accept-excess-size':('if(e.old.size>AVX_MAX_FILE||e.new_content.size>AVX_MAX_FILE)','if(0&&(e.old.size>AVX_MAX_FILE||e.new_content.size>AVX_MAX_FILE))'),
}
def main():
 src=(ROOT/'Software/tools/atlas_vfat_recovery_digest.c').read_text()
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after) in CASES.items():
   assert src.count(before)==1
   file=Path(td)/(name+'.c');file.write_text(src.replace(before,after,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_vfat_recovery_digest.py'),'--source',str(file)],capture_output=True,text=True,timeout=60)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name)
 print('PASS',len(CASES),'compiled digest defects rejected')
if __name__=='__main__':main()

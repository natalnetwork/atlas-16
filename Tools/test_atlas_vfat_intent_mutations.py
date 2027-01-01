"""Reject compiling intent persistence defects, never run against real media."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES={
 'volume-mismatch':('CRYPTO_memcmp(v,i.volume_receipt,32)','((void)CRYPTO_memcmp(v,i.volume_receipt,32),0)','intent'),
 'transaction-mismatch':('CRYPTO_memcmp(t,i.transaction,16)','((void)CRYPTO_memcmp(t,i.transaction,16),0)','intent'),
 'no-record-hash':('CRYPTO_memcmp(check,b+CHECK,32)','((void)CRYPTO_memcmp(check,b+CHECK,32),0)','intent'),
 'allow-reserved-data':('!zero(b+141,CHECK-141)','(!zero(b+141,CHECK-141)&&0)','intent'),
 'no-exclusive-file':('O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW','O_WRONLY|O_CREAT|O_NOFOLLOW','intent'),
 'no-lock':('if(!rc&&flock(fd,(exclusive?LOCK_EX:LOCK_SH)|LOCK_NB))','if(!rc&&((void)flock(fd,(exclusive?LOCK_EX:LOCK_SH)|LOCK_NB),0))','intent'),
 'allow-hardlink':('st->st_nlink==1&&st->st_size==WIRE','st->st_nlink>=1&&st->st_size==WIRE','intent'),
 'bad-root-mode':('(s.st_mode&07777)!=0700','((s.st_mode&07777)!=0700&&0)','intent'),
 'file-sync-omitted':('||fsync(fd)))','||0))','intent_faults'),
 'directory-sync-omitted':('if(!rc&&fsync(s.fd))','if(!rc&&0)','intent_faults'),
 'accept-readback-fault':('if(!rc)rc=read_wire(&s,actual);','if(!rc){int x=read_wire(&s,actual);if(x)memcpy(actual,wire,WIRE);}','intent_faults'),
}
def main():
 src=(ROOT/'Software/tools/atlas_vfat_intent.c').read_text()
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after,test) in CASES.items():
   assert src.count(before)==1,(name,src.count(before));p=Path(td)/(name+'.c');p.write_text(src.replace(before,after,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools'/('test_atlas_vfat_'+test+'.py')),'--source',str(p)],capture_output=True,text=True,timeout=60)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name)
 print('PASS',len(CASES),'compiled durable intent defects rejected')
if __name__=='__main__':main()

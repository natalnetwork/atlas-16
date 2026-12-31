"""Compiling defects must be detected by the guarded replacement tests."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES={
 'wrong-old-bytes':('if(!z.code&&n&&memcmp(buf,data,n))z=r(AVX_VERIFY,0,phase);','if(!z.code&&n&&memcmp(buf,data,n)&&0)z=r(AVX_VERIFY,0,phase);','replace'),
 'backup-not-reserved':('&&strcmp(out,BACKUP_NAME);',';','replace'),
 'unresolved-backup':('if(!strcmp(name,BACKUP_NAME)){v->stopped=1;','if(0&&!strcmp(name,BACKUP_NAME)){v->stopped=1;','replace'),
 'omit-original-recheck':('z=expected_old(v,oldfd,row->actual,&oldst,old_data,old_n,AVX_BACKUP);','z=gate(v,AVX_BACKUP);','replace'),
 'destructive-move':('v->fd,to,RENAME_NOREPLACE)','v->fd,to,0)','replace_faults'),
 'omit-backup-flush':('z=sync_directory(v,AVX_BACKUP);','z=gate(v,AVX_BACKUP);','replace_faults'),
 'omit-backup-readback':('z=verify_named(v,BACKUP_NAME,&oldst,old_data,old_n,AVX_BACKUP);','z=gate(v,AVX_BACKUP);','replace_faults'),
 'omit-new-readback':('z=verify_named(v,row->actual,&newst,new_data,new_n,AVX_FINAL);','z=gate(v,AVX_FINAL);','replace_faults'),
 'early-backup-delete':('if(!z.code)z=sync_directory(v,AVX_FINAL);','if(!z.code&&unlinkat(v->fd,BACKUP_NAME,0))z=io(errno,AVX_FINAL);\n    if(!z.code)z=sync_directory(v,AVX_FINAL);','replace'),
 'omit-retire-flush':('z=sync_directory(v,AVX_RETIRE);','z=gate(v,AVX_RETIRE);','replace_faults'),
 'no-sticky-unknown':('v->stopped=1;return r(AVX_UNKNOWN,why.error,why.phase);','(void)v;return r(AVX_UNKNOWN,why.error,why.phase);','replace_faults'),
}
def main():
 src=(ROOT/'Software/tools/atlas_vfat_exchange.c').read_text()
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after,test) in CASES.items():
   assert src.count(before)==1,(name,src.count(before))
   p=Path(td)/(name+'.c');p.write_text(src.replace(before,after,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools'/('test_atlas_vfat_'+test+'.py')),'--source',str(p)],capture_output=True,text=True,timeout=60)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name)
 print('PASS',len(CASES),'compiled guarded replacement mutants rejected')
if __name__=='__main__':main()

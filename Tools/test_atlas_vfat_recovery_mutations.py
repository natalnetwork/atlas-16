"""Compiled mutations for recovery observation (not authority)."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES={
 'skip-final-snapshot':('if(!z.code)z=scan_mode(&v,&after,1);','if(!z.code)after=before;','recovery_inspect'),
 'ignore-snapshot-change':('if(!z.code&&!same_listing(&before,&after))','if(!z.code&&!same_listing(&before,&after)&&0)','recovery_inspect'),
 'skip-final-guard':('if(!z.code)z=gate(&v,AVX_READ);','if(!z.code)z=r(AVX_OK,0,AVX_READ);','recovery_inspect'),
 'wrong-new-bytes':('if(n==new_n&&(!n||!memcmp(buf,new_data,n)))','if(n==new_n&&(!n||((void)memcmp(buf,new_data,n),1)))','recovery_inspect'),
 'wrong-old-bytes':('if(n==old_n&&(!n||!memcmp(buf,old,n)))','if(n==old_n&&(!n||((void)memcmp(buf,old,n),1)))','recovery_inspect'),
 'partial-report-on-error':('if(!z.code)z=scan_mode(&v,&after,1);','*out=report;\n    if(!z.code)z=scan_mode(&v,&after,1);','recovery_inspect'),
 'normal-session-resumes-artifacts':('return scan_mode(v,list,0);','return scan_mode(v,list,1);','recovery_inspect'),
 'read-atime-metadata':('pin_existing_mode(v,row->actual,&start,1)','pin_existing_mode(v,row->actual,&start,0)','recovery_faults'),
 'directory-atime-metadata':('(recovery?O_NOATIME:0)','(recovery?0:0)','recovery_faults'),
 'wrong-backup-classification':('return AVXR_OLD_BACKUP;','return AVXR_NEW_WITH_BACKUP;','recovery_inspect'),
}
def main():
 src=(ROOT/'Software/tools/atlas_vfat_exchange.c').read_text()
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after,test) in CASES.items():
   assert src.count(before)==1,(name,src.count(before))
   path=Path(td)/(name+'.c');path.write_text(src.replace(before,after,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools'/('test_atlas_vfat_'+test+'.py')),'--source',str(path)],capture_output=True,text=True,timeout=60)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name)
 print('PASS',len(CASES),'compiled recovery mutants rejected')
if __name__=='__main__':main()

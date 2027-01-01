"""Compiled same-boot volume-identity defects, synthetic kernel metadata only."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES={
 'omit-boot-from-receipt':('EVP_DigestUpdate(ctx,boot,16)==1','((void)boot,1)','receipt'),
 'omit-inventory-from-receipt':('EVP_DigestUpdate(ctx,wire,n)==1','((void)wire,(void)n,1)','receipt'),
 'ignore-previous-loss':('if(!p||p->lost)return ESTALE;','if(!p)return ESTALE;','receipt'),
 'wrong-boot-fs':('(unsigned long)fs.f_type!=PROC_SUPER_MAGIC','((unsigned long)fs.f_type!=PROC_SUPER_MAGIC&&0)','receipt'),
 'accept-zero-boot':('ok=at==16&&hi==-1&&nonzero;','ok=at==16&&hi==-1&&(nonzero||1);','receipt'),
 'accept-upper-boot':("if(c>='a'&&c<='f')return c-'a'+10;","if(c>='A'&&c<='F')return c-'A'+10;if(c>='a'&&c<='f')return c-'a'+10;",'receipt'),
 'skip-live-disk-scope':('int rc=verified_scope(scope,&scope->original);if(rc!=AVDS_PRESENT)','int rc=AVDS_PRESENT;if(rc!=AVDS_PRESENT)','scope'),
 'omit-diskseq-in-wire':('put64(out,scope->inventory.diskseq);','put64(out,0);','scope'),
}
def main():
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after,which) in CASES.items():
   src=(ROOT/'Software/tools'/('atlas_vfat_volume_receipt.c' if which=='receipt' else 'atlas_vfat_device_scope.c')).read_text();assert src.count(before)==1,(name,src.count(before))
   p=Path(td)/(name+'.c');p.write_text(src.replace(before,after,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_vfat_volume_receipt.py'),'--source' if which=='receipt' else '--scope-source',str(p)],capture_output=True,text=True,timeout=60)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name)
 print('PASS',len(CASES),'compiled volume receipt mutations rejected')
if __name__=='__main__':main()

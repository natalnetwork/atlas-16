"""Compile defects in retained external replacement composition."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES={
 'allow-missing-receipt':('e||zero(observed,32)','e||(zero(observed,32)&&0)'),
 'ignore-new-receipt':('else if(CRYPTO_memcmp(observed,b->receipt,32))','else if(CRYPTO_memcmp(observed,b->receipt,32)&&0)'),
 'ignore-record-swap':('if(b->record_fd>=0&&!record_current(b))','if(b->record_fd>=0&&!record_current(b)&&0)'),
 'skip-intent-create':('out->intent_code=atlas_vfat_intent_create_guarded(root,guard,guard_ctx,&in);','out->intent_code=AVI_INTENT_OK;'),
 'unbound-replacement':('out->exchange=atlas_vfat_exchange_replace_extra(v,in.name,o,old_n,n,new_n,receipt_guard,&b);','out->exchange=atlas_vfat_exchange_replace(v,in.name,o,old_n,n,new_n);'),
 'wrong-new-record-hash':('hash(n,new_n,in.new_content.digest)','hash(o,old_n,in.new_content.digest)'),
 'mutable-payload':('replace_extra(v,in.name,o,old_n,n,new_n,receipt_guard,&b)','replace_extra(v,in.name,o,old_n,new_data,new_n,receipt_guard,&b)'),
 'ignore-recovery-volume':('atlas_vfat_intent_read_guarded(internal,iguard,ictx,transaction,b.receipt,&in)','atlas_vfat_intent_read_guarded(internal,iguard,ictx,transaction,(const uint8_t[32]){1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32},&in)'),
}
def main():
 src=(ROOT/'Software/tools/atlas_vfat_intent_replace.c').read_text()
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after) in CASES.items():
   assert src.count(before)==1,(name,src.count(before));p=Path(td)/(name+'.c');p.write_text(src.replace(before,after,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_vfat_intent_replace.py'),'--source',str(p)],capture_output=True,text=True,timeout=60)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name)
 print('PASS',len(CASES),'compiled intent composition defects rejected')
if __name__=='__main__':main()

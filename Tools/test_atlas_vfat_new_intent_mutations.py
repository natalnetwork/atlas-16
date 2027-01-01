"""Compile defects in distinct creation record and durable composition."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES={
 'wire-type-confused':('memcpy(b,create?new_magic:magic,8);','memcpy(b,((void)create,magic),8);','intent','new_intent'),
 'creation-old-field-accepted':('(!create||zero(b+69,36))','(!create||zero(b+69,36)||1)','intent','new_intent'),
 'new-reader-legacy':('read_record(root,guard,ctx,txn,volume,&i,1)','read_record(root,guard,ctx,txn,volume,&i,0)','intent','new_intent'),
 'skip-new-intent':('out->intent_code=atlas_vfat_new_intent_create_guarded(root,guard,guard_ctx,&in);','out->intent_code=AVI_INTENT_OK;','intent_replace','new_intent_create'),
 'unbound-create':('atlas_vfat_exchange_create_extra(v,in.name,copy,n,receipt_guard,&b)','atlas_vfat_exchange_create(v,in.name,copy,n)','intent_replace','new_intent_create'),
 'backup-ignored':('if(!backup->present){','if(!backup->present||1){','intent_replace','new_intent_create'),
 'ignore-new-observation-receipt':('atlas_vfat_new_intent_read_guarded(internal,iguard,ictx,transaction,b.receipt,&in)','atlas_vfat_new_intent_read_guarded(internal,iguard,ictx,transaction,(const uint8_t[32]){1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32},&in)','intent_replace','new_intent_create'),
}
def main():
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after,source,test) in CASES.items():
   src=(ROOT/'Software/tools'/('atlas_vfat_'+source+'.c')).read_text();assert src.count(before)==1,(name,src.count(before));p=Path(td)/(name+'.c');p.write_text(src.replace(before,after,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools'/('test_atlas_vfat_'+test+'.py')),'--source',str(p)],capture_output=True,text=True,timeout=60)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name)
 print('PASS',len(CASES),'compiled new intent defects rejected')
if __name__=='__main__':main()

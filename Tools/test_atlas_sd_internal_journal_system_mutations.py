#!/usr/bin/env python3
"""Compiling weakened guards must fail inside the isolated ARM VM."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'Software/tools/atlas_sd_internal_journal.c'
def main(argv):
 original=SOURCE.read_text()
 variants=[
  ('ignore ongoing SD layout','static int pinned(atlas_sd_internal_journal *s){','static int pinned(atlas_sd_internal_journal *s){\n    if(1)return 1;', 'PASS actual ext4 retained record', 'r.profile==profile'),
  ('ignore internal scope check','atlas_internal_journal_scope_check(s->journal)!=AVI_INTENT_OK||','0||','PASS actual MBR byte loss','atlas_sd_internal_journal_check(scope)==AVI_INTENT_LOST'),
 ]
 if '--card' in argv:
  variants.append(('ignore CID scope','(s->card_bound&&!atlas_sd_cid_match(s->diskfd,s->disk,s->diskseq,s->cid))','0','mmcblk0','OPEN_SCOPE(b,db,sb,id,&scope)!=AVI_INTENT_OK'))
  variants.append(('ignore receipt capacity','(s->required_bytes&&a!=s->required_bytes)||','0||','mmcblk0','atlas_sd_internal_journal_open_receipt(a,da,sa,receipt,sizeof receipt,nonce,kernel,dtb,id,&scope)!=AVI_INTENT_OK'))
 with tempfile.TemporaryDirectory() as td:
  for i,(name,old,new,marker,failed) in enumerate(variants):
   assert original.count(old)==(2 if name=='ignore CID scope' else 1),name
   mutant=Path(td)/f'mutant{i}.c';mutant.write_text(original.replace(old,new))
   cmd=[sys.executable,str(ROOT/'Tools/test_atlas_sd_internal_journal_system.py'),*argv,'--scope-source',str(mutant)]
   r=subprocess.run(cmd,capture_output=True,text=True,timeout=210)
   assert r.returncode!=0 and marker in r.stderr and failed in r.stderr and 'ATLAS SD INTERNAL VM FAIL' in r.stderr,(name,r.returncode,r.stdout[-1000:],r.stderr[-3000:])
   print('PASS actual VM compiling mutation rejected:',name,flush=True)
if __name__=='__main__':main(sys.argv[1:])

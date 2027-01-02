#!/usr/bin/env python3
"""Compiling weakened CID/geometry fences must fail inside the actual VM."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];SOURCE=ROOT/'Software/tools/atlas_sd_boot_card.c'
def main(argv):
 original=SOURCE.read_text()
 variants=[
  ('ignore expected CID','&&!memcmp(a.cid,pin,16)','&&1','!atlas_sd_cid_match(a,sd,seq,wrong)'),
  ('ignore disk sequence','actual==seq&&','((void)seq,1)&&','!atlas_sd_cid_match(a,sd,seq+1,CID)'),
  ('ignore canonical MBR failure','atlas_sd_layout_capture(held,disk,seq,&out)&&','(atlas_sd_layout_capture(held,disk,seq,&out)||1)&&','!atlas_sd_boot_card_layout_match(fd,d,seq,cid,&r)'),
 ]
 with tempfile.TemporaryDirectory() as td:
  for i,(name,old,new,error) in enumerate(variants):
   assert original.count(old)==1,name
   mutant=Path(td)/f'mutant{i}.c';mutant.write_text(original.replace(old,new))
   cmd=[sys.executable,str(ROOT/'Tools/test_atlas_sd_boot_card_system.py'),*argv,'--source',str(mutant)]
   r=subprocess.run(cmd,capture_output=True,text=True,timeout=240)
   assert r.returncode!=0 and 'PASS actual Linux SDHC sysfs CID' in r.stderr and error in r.stderr and 'ATLAS SD CARD VM FAIL' in r.stderr,(name,r.returncode,r.stdout[-1000:],r.stderr[-4000:])
   print('PASS actual VM compiling mutation rejected:',name,flush=True)
if __name__=='__main__':main(sys.argv[1:])

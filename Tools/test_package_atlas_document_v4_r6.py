#!/usr/bin/env python3
"""R6 board-only reset qualification from the exact actual R4 baseline."""
import argparse,io,json,subprocess,tempfile,zipfile
from pathlib import Path
try:from package_atlas_document_v4_r6 import package,NAME,MAP_NAME
except ImportError as e:raise AssertionError('missing R6 exact reset package') from e
from prepare_file_document_continuity_board import TOP
from prepare_file_document_qualified_reset_board import verify
from review_atlas_document_v4_map import kit_data

def unpack(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:return {n.split('/',1)[1]:z.read(n) for n in z.namelist()}
def main():
 p=argparse.ArgumentParser()
 for n in ('r4','fit','detail','detailkit','qsys','iv'):p.add_argument(n,type=Path)
 a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);out=d/'r6.zip';package(a.r4,a.fit,a.detail,a.detailkit,a.qsys,a.iv,out)
  with zipfile.ZipFile(a.r4) as z:old=unpack(z.read('Atlas16-Document-v4-Rebuild-Fit-R4/source-map-r4.zip'))
  with zipfile.ZipFile(out) as z:new=unpack(z.read(NAME+'/source-map-r6.zip'));z.extractall(d)
  assert old.keys()==new.keys()
  expected={'SOURCE-SHA256SUMS','map-review.json','START-HIER.txt','synth.sh','rtl/'+TOP+'.sv','collect_atlas_document_qts_bsp.py'}
  assert {k for k in old if old[k]!=new[k]}==expected
  assert old['atlas_document_v4_map.qsf']==new['atlas_document_v4_map.qsf'] and old['atlas_document_v4_map.sdc']==new['atlas_document_v4_map.sdc']
  assert verify(old['rtl/'+TOP+'.sv'].decode(),new['rtl/'+TOP+'.sv'].decode())
  assert json.loads(new['map-review.json'])['key_reset_qualified'] and json.loads(new['map-review.json'])['placement_seed']==2
  root=d/NAME;kit_data(root/'source-map-r6.zip');subprocess.run(['python','rebuild.py','extract','source-map-r6.zip',str(root)],cwd=root,check=True)
  subprocess.run(['bash','-n','run.sh','fit.sh'],cwd=root,check=True);subprocess.run(['bash','-n','synth.sh'],cwd=root/MAP_NAME,check=True)
  subprocess.run(['sha256sum','--strict','-c','SOURCE-SHA256SUMS'],cwd=root/MAP_NAME,check=True,stdout=subprocess.DEVNULL)
  bad=d/'wrong-detail.zip'
  try:package(a.r4,a.fit,a.fit,a.detailkit,a.qsys,a.iv,bad)
  except ValueError:pass
  else:raise AssertionError('wrong detail admitted')
 print('PASS R6 exact shell-only source delta, vendor declaration elaboration, unchanged seed/Qsys/SDC/pins, wrong evidence refusal')
if __name__=='__main__':main()

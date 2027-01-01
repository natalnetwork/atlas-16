#!/usr/bin/env python3
"""Exact structural R6->R8 delta, old evidence and seed mismatch rejection."""
import argparse,io,json,subprocess,tempfile,zipfile
from pathlib import Path
from package_atlas_document_v4_r8 import package,NAME,MAP_NAME,TOP,REV
from review_atlas_document_v4_map import kit_data
from review_atlas_document_v4_rebuild_fit import require_seed
from prepare_file_document_sector_store import patch_cpu,patch_top

def unpack(source):
 with zipfile.ZipFile(io.BytesIO(source)) as z:return {n.split('/',1)[1]:z.read(n) for n in z.namelist()}

def reject(call):
 try:call()
 except ValueError:return
 raise AssertionError('unsafe package input accepted')

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('r6','r6e','r6detail','r6detailkit','r7','r7e','qsys','iv'):p.add_argument(n,type=Path)
 a=p.parse_args();args=(a.r6,a.r6e,a.r6detail,a.r6detailkit,a.r7,a.r7e,a.qsys,a.iv)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);out=d/'r8.zip';package(*args,out)
  with zipfile.ZipFile(a.r6) as z:old=unpack(z.read('Atlas16-Document-v4-Rebuild-Fit-R6/source-map-r6.zip'))
  with zipfile.ZipFile(out) as z:
   new=unpack(z.read(NAME+'/source-map-r8.zip'));assert z.testzip() is None;z.extractall(d)
  allowed={'rtl/hack_cpu.sv','rtl/atlas16_top.sv','rtl/'+TOP+'.sv','collect_atlas_document_qts_bsp.py','SOURCE-SHA256SUMS','map-review.json','synth.sh','START-HIER.txt'}
  assert old.keys()==new.keys() and {k for k in old if old[k]!=new[k]}==allowed
  assert new['rtl/hack_cpu.sv'].decode()==patch_cpu(old['rtl/hack_cpu.sv'].decode())
  assert new['rtl/atlas16_top.sv'].decode()==patch_top(old['rtl/atlas16_top.sv'].decode())
  assert b'.FILE_DOCUMENT_SECTOR_STORE(1)' in new['rtl/'+TOP+'.sv']
  assert b'FILE_DOCUMENT_READ_PIPELINE' not in new['rtl/atlas16_top.sv']
  assert new[REV+'.qsf']==old[REV+'.qsf'] and new['QSYS-SHA256SUMS']==old['QSYS-SHA256SUMS']
  assert b'NUM_PARALLEL_PROCESSORS 4' in new[REV+'.qsf'] and b'SEED 2' in new[REV+'.qsf']
  meta=json.loads(new['map-review.json']);assert meta['kit_name']==MAP_NAME and meta['sector_store_isolated'] and meta['key_reset_qualified'] and meta['placement_seed']==2
  root=d/NAME;kit_data(root/'source-map-r8.zip')
  subprocess.run(['python','rebuild.py','extract','source-map-r8.zip',str(root)],cwd=root,check=True)
  subprocess.run(['bash','-n','run.sh','fit.sh'],cwd=root,check=True);subprocess.run(['bash','-n','synth.sh'],cwd=root/MAP_NAME,check=True)
  subprocess.run(['sha256sum','--strict','-c','SOURCE-SHA256SUMS'],cwd=root/MAP_NAME,check=True,stdout=subprocess.DEVNULL)
  assert require_seed(b'; Fitter Initial Placement Seed ; 2 ;\n',2)==2
  reject(lambda:require_seed(b'; Fitter Initial Placement Seed ; 3 ;\n',2))
  reject(lambda:package(*args,out));reject(lambda:package(a.r6,a.r7e,a.r6detail,a.r6detailkit,a.r7,a.r7e,a.qsys,a.iv,d/'bad1.zip'))
  reject(lambda:package(a.r6,a.r6e,a.r6detail,a.r6detailkit,a.r7,a.r6e,a.qsys,a.iv,d/'bad2.zip'))
  reject(lambda:patch_top(new['rtl/atlas16_top.sv'].decode()))
  reject(lambda:patch_cpu(new['rtl/hack_cpu.sv'].decode()))
 print('PASS R8 exact source whitelist, unchanged R6 seed/Qsys/constraints, extraction and wrong evidence refusal')
if __name__=='__main__':main()

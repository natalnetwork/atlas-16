#!/usr/bin/env python3
"""Synthetic R4 combined review exercises the real R4 reader.
Copied R2 reports are NOT R4 timing results. Used only for seed/gate refusals.
"""
import argparse,io,json,re,tarfile,tempfile,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_document_v4_map import NAME_R4,REV
from package_atlas_document_v4_fit import build_gate
from review_atlas_document_v4_map import get_evidence,manifest
from review_atlas_document_v4_fit import archive_rows
from review_atlas_document_v4_rebuild_fit import review,MAP,FIT

def write(path,rows):
 with tarfile.open(path,'w:gz') as t:
  for n,b in rows.items():
   info=tarfile.TarInfo(n);info.size=len(b);t.addfile(info,io.BytesIO(b))
def main():
 p=argparse.ArgumentParser();p.add_argument('r2e',type=Path);p.add_argument('r4kit',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);mp=d/'r2map.tar.gz';fp=d/'r2fit.tar.gz';mapkit=d/'r4map.zip'
  with tarfile.open(a.r2e) as t:
   for name,out in ((MAP,mp),(FIT,fp)):
    m=next(x for x in t if PurePosixPath(x.name).as_posix()==name);out.write_bytes(t.extractfile(m).read())
  with zipfile.ZipFile(a.r4kit) as z:mapkit.write_bytes(z.read('Atlas16-Document-v4-Rebuild-Fit-R4/source-map-r4.zip'))
  mr=get_evidence(mp);fr=archive_rows(fp)
  with zipfile.ZipFile(mapkit) as z:
   for n in ('SOURCE-SHA256SUMS','map-review.json'):mr[n]=z.read(NAME_R4+'/'+n)
  mr['post-source-check.log']=''.join(n+': OK\n' for n in manifest(mr['SOURCE-SHA256SUMS'])).encode()
  newmap=d/'r4map.tar.gz';write(newmap,mr)
  gate=build_gate(newmap,mapkit,NAME_R4);fr['SOURCE-SHA256SUMS']=mr['SOURCE-SHA256SUMS'];fr['map-gate.json']=(json.dumps(gate,sort_keys=True,indent=2)+'\n').encode()
  newfit=d/'r4fit.tar.gz';combined=d/'r4combined.tar.gz'
  def combine():
   write(newfit,fr);write(combined,{'gate.log':b'synthetic fixture only\n',MAP.replace('R2','R4'):newmap.read_bytes(),FIT.replace('R2','R4'):newfit.read_bytes()})
  combine()
  try:review(combined,a.r4kit,NAME_R4)
  except ValueError as e:assert 'actual Fitter placement seed' in str(e),e
  else:raise AssertionError('R4 accepted with actual report seed 1')
  report=fr[REV+'.fit.rpt'];modified,n=re.subn(rb'(; Fitter Initial Placement Seed\s*;\s*)1(\s*;)',rb'\g<1>2\g<2>',report);assert n==1
  fr[REV+'.fit.rpt']=modified;combine();result=review(combined,a.r4kit,NAME_R4)
  assert result['fit']['placement_seed']==2 and result['fit']['fit_success'] and not result['physical_access_allowed'] and not result['boot_qualified'] and result['fit']['worst_setup_slack_ns']==-0.692
 print('PASS synthetic R4 combined report path, actual seed-1 report refusal, seed-2 fixture; no real R4 timing result')
if __name__=='__main__':main()

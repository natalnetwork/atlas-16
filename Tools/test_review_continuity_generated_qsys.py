#!/usr/bin/env python3
"""Rebind an exact already-generated v2 Qsys inventory to a synthetic v4 shell.

No new Qsys generation, vendor execution, physical address approval or fit.
The original evidence is not changed. The copied test is explicitly synthetic.
"""
import argparse,contextlib,io,shutil,tempfile
from pathlib import Path
from prepare_file_document_board import TOP as V2
from prepare_file_document_lifetime_board import TOP as V3
from prepare_file_document_continuity_board import TOP as V4,derive
from review_full_file_qsys import review


def main():
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);canonical=d/'canonical';candidate=d/'candidate';original=a.root
  with contextlib.redirect_stdout(io.StringIO()):derive(canonical)
  shutil.copytree(original,candidate)
  (candidate/(V2+'.sv')).unlink()
  for n in (V4+'.sv','board_source.json','atlas_file_document_hps_source.json'):
   shutil.copyfile(canonical/n,candidate/n)
  base=review(original,document=True)
  result=review(candidate,continuity=True)
  assert result['status']=='full_document_continuity_generated_inventory_review_only'
  assert result['referenced_file_sha256']==base['referenced_file_sha256']
  assert result['relative_windows']==base['relative_windows'] and not result['physical_access_allowed']
  for other in (V2,V3):
   p=candidate/(other+'.sv');p.write_text('// conflicting profile shell')
   try:review(candidate,continuity=True)
   except ValueError:pass
   else:raise AssertionError('conflicting shell accepted')
   p.unlink()
  try:review(candidate,document=True)
  except ValueError:pass
  else:raise AssertionError('continuity shell accepted as v2')
  print('PASS synthetic v4 shell bound to exact existing generated v2 Qsys inventory; 3 profile confusions rejected')
if __name__=='__main__':main()

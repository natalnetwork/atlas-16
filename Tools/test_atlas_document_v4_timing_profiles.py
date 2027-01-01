#!/usr/bin/env python3
"""Actual R3 fitted report gate; narrow observed vendor metadata exception only."""
import argparse, io, json, shutil, subprocess, tarfile, tempfile, zipfile
from pathlib import Path, PurePosixPath
from package_atlas_document_v4_timing import package
from package_atlas_document_v4_map import NAME_R3, OUTDIR, REV
from review_atlas_document_v4_map import get_evidence
from review_atlas_document_v4_fit import archive_rows

def main():
 p=argparse.ArgumentParser();p.add_argument('combined',type=Path);p.add_argument('kit',type=Path);p.add_argument('qsys',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);out=d/'timing.zip';package(a.combined,a.kit,out,profile=NAME_R3)
  with zipfile.ZipFile(out) as z:z.extractall(d)
  root=d/'Atlas16-Document-v4-Timing-R3';project=d/'project';project.mkdir()
  with zipfile.ZipFile(a.kit) as z:base=z.read('Atlas16-Document-v4-Rebuild-Fit-R3/source-map-r3.zip')
  with zipfile.ZipFile(io.BytesIO(base)) as z:
   for n in z.namelist():
    p=project/n[len(NAME_R3)+1:];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
  subprocess.run(['python',str(project/'copy_qsys.py'),str(a.qsys.resolve())],cwd=project,check=True,capture_output=True)
  maps=NAME_R3+'/'+NAME_R3+'-Evidence.tar.gz';fits=NAME_R3+'/Atlas16-Document-v4-Fit-R3-Evidence.tar.gz'
  with tarfile.open(a.combined) as t:
   for target in (maps,fits):
    m=next(m for m in t if PurePosixPath(m.name).as_posix()==target);(d/Path(target).name).write_bytes(t.extractfile(m).read())
  mr=get_evidence(d/Path(maps).name);fr=archive_rows(d/Path(fits).name);(project/OUTDIR).mkdir();(project/'evidence').mkdir()
  for n,b in mr.items():
   if n.startswith(REV+'.map.'):rel=OUTDIR+'/'+n
   elif n.startswith('post-'):rel='evidence/'+n
   elif n.startswith('handoff/'):continue
   else:rel=n
   (project/rel).write_bytes(b)
  for n,b in fr.items():
   if n=='map-gate.json':continue
   rel=OUTDIR+'/'+n if n.startswith(REV+'.') or n=='hps_sdram_p0_summary.csv' else n;(project/rel).write_bytes(b)
  def check():return subprocess.run(['python',str(root/'verify_local.py'),str(project)],capture_output=True,text=True)
  assert check().returncode==0
  qsf=project/(REV+'.qsf');original=qsf.read_bytes();qsf.write_bytes(original+b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"')
  assert check().returncode==0,'known exact append should pass'
  qsf.write_bytes(original+b'\nset_global_assignment -name LAST_QUARTUS_VERSION "unverified"');assert check().returncode!=0
  qsf.write_bytes(original+b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"');(project/OUTDIR/(REV+'.fit.rpt')).write_bytes(b'changed');assert check().returncode!=0
  subprocess.run(['bash','-n',str(root/'timing.sh')],check=True)
  try:package(a.combined,a.kit,d/'wrong.zip',profile=NAME_R3.replace('R3','R4'))
  except (ValueError,KeyError):pass
  else:raise AssertionError('wrong profile evidence accepted')
 print('PASS R3 timing gate actual source/report integrity, exact metadata-only variant, bad source/report/profile refusal')
if __name__=='__main__':main()

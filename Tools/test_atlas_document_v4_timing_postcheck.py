"""Recreate exact returned project evidence and prove narrow QSF append verifier."""
import argparse,io,json,subprocess,sys,tarfile,tempfile,zipfile,shutil
from pathlib import Path,PurePosixPath
from package_atlas_document_v4_timing_postcheck import NAME,RESULT,QSF
from package_atlas_document_v4_map import NAME_R2,OUTDIR
from review_atlas_document_v4_map import get_evidence
from review_atlas_document_v4_fit import archive_rows
from review_atlas_document_v4_timing import read_archive
from review_atlas_document_v4_rebuild_fit import MAP,FIT

def main():
 p=argparse.ArgumentParser();p.add_argument('combined',type=Path);p.add_argument('mapkit',type=Path);p.add_argument('timing',type=Path);p.add_argument('qsf',type=Path);p.add_argument('postkit',type=Path);p.add_argument('qsys',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);project=d/'project';project.mkdir();kit=d/'kit';kit.mkdir()
  with zipfile.ZipFile(a.mapkit) as z:
   for n in z.namelist():
    p=project/n[len(NAME_R2)+1:];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
  subprocess.run([sys.executable,str(project/'copy_qsys.py'),str(a.qsys.resolve())],cwd=project,check=True,capture_output=True)
  with tarfile.open(a.combined) as t:
   for target in (MAP,FIT):
    m=next(m for m in t if PurePosixPath(m.name).as_posix()==target);(d/Path(target).name).write_bytes(t.extractfile(m).read())
  m=get_evidence(d/Path(MAP).name);f=archive_rows(d/Path(FIT).name)
  (project/OUTDIR).mkdir();(project/'evidence').mkdir()
  for n,b in m.items():
   if n.startswith('atlas_document_v4_map.map.'):rel=OUTDIR+'/'+n
   elif n.startswith('post-'):rel='evidence/'+n
   elif n.startswith('handoff/'):continue
   else:rel=n
   (project/rel).write_bytes(b)
  for n,b in f.items():
   if n=='map-gate.json':continue
   rel=OUTDIR+'/'+n if n.startswith('atlas_document_v4_map.') or n=='hps_sdram_p0_summary.csv' else n;(project/rel).write_bytes(b)
  (project/QSF).write_bytes(a.qsf.read_bytes());(project/'document_timing_evidence').mkdir()
  for n,b in read_archive(a.timing).items():(project/'document_timing_evidence'/n).write_bytes(b)
  shutil.copyfile(a.timing,project/a.timing.name)
  with zipfile.ZipFile(a.postkit) as z:z.extractall(kit)
  root=kit/NAME;run=subprocess.run([sys.executable,str(root/'check.py'),str(project)],capture_output=True,text=True)
  assert run.returncode==0,(run.stdout,run.stderr,(root/RESULT).read_text() if (root/RESULT).exists() else '')
  r=json.loads((root/RESULT).read_text());assert r['first']['exit_code']==0 and r['second']['exit_code']==0 and r['handoff_manifest']['handoff_location'] is None
  from review_atlas_document_v4_timing_postcheck import review as postreview
  from package_atlas_document_v4_timing_postcheck import HANDOFF
  checked=postreview(a.timing,a.postkit,root/RESULT,root/HANDOFF)
  assert checked['timing']['reports_complete'] and checked['timing']['independent_postcheck_verified'] and not checked['physical_access_allowed']
  wrong=dict(r);wrong['second']=dict(r['second'],exit_code=1);bad_json=d/'bad.json';bad_json.write_text(json.dumps(wrong))
  try:postreview(a.timing,a.postkit,bad_json,root/HANDOFF)
  except ValueError:pass
  else:raise AssertionError('failed postcheck accepted')
  (project/QSF).write_bytes(a.qsf.read_bytes()+b'\n# changed')
  bad=subprocess.run([sys.executable,str(root/'verify_local.py'),str(project)],capture_output=True,text=True);assert bad.returncode!=0 and 'source/report changed' in bad.stderr
  (project/QSF).write_bytes(a.qsf.read_bytes());(project/'document_timing_evidence/sys_setup_slow_hot.rpt').write_bytes(b'changed report')
  bad=subprocess.run([sys.executable,str(root/'verify_local.py'),str(project)],capture_output=True,text=True);assert bad.returncode!=0 and 'source/report changed' in bad.stderr
  print('PASS exact observed QSF append and all returned Fit/STA/timing hashes; refused changed QSF/report')
if __name__=='__main__':main()

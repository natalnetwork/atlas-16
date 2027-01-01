"""One ZIP rebuilds exact R2 Map and performs fit only after local retention checks."""
import argparse,hashlib,io,os,subprocess,sys,tarfile,tempfile,zipfile
from pathlib import Path
from review_atlas_document_v4_map import get_evidence
from package_atlas_document_v4_fit import NAME as FIT,package as fit_package
from package_atlas_document_v4_map import REV,OUTDIR,NAME_R2

def main():
 p=argparse.ArgumentParser();p.add_argument('map_archive',type=Path);p.add_argument('map_kit',type=Path);p.add_argument('qsys_root',type=Path);a=p.parse_args()
 try:from package_atlas_document_v4_rebuild_fit import package,NAME,RESULT
 except ImportError:raise AssertionError('single rebuild and fit kit missing') from None
 rows=get_evidence(a.map_archive)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);kit=d/'rebuild.zip';package(a.map_archive,a.map_kit,kit)
  exact=d/'fit.zip';fit_package(a.map_archive,a.map_kit,exact)
  with zipfile.ZipFile(exact) as z:expected=z.read(FIT+'/map-gate.json')
  fixture=d/'fixture';fixture.mkdir()
  for n,b in rows.items():
   if n.startswith(REV+'.'):(fixture/n).write_bytes(b)
  (fixture/'map.log').write_bytes(rows['map.log'])
  def fake_map(bad):
   path=d/'map';path.write_text('#!/bin/bash\nset -eu\n[[ "$*" == '+repr('--read_settings_files=on --write_settings_files=off '+REV+' -c '+REV)+' ]]\nmkdir '+OUTDIR+'\ncp '+str(fixture)+'/'+REV+'.map.summary '+OUTDIR+'/\n'+('printf "Analysis & Synthesis report\\n" > '+OUTDIR+'/'+REV+'.map.rpt\n' if bad else 'cp '+str(fixture)+'/'+REV+'.map.rpt '+OUTDIR+'/\n')+'cat '+str(fixture)+'/map.log\n');path.chmod(0o755);return path
  def fake(name):
   path=d/name;path.write_text('#!/bin/bash\ntouch '+name+'.executed\nexit 0\n');path.chmod(0o755);return path
  for bad in (False,True):
   tmp=d/str(bad);tmp.mkdir();
   with zipfile.ZipFile(kit) as z:z.extractall(tmp)
   w=tmp/NAME;env={**os.environ,'QUARTUS_MAP':str(fake_map(bad)),'QUARTUS_FIT':str(fake('fit')),'QUARTUS_STA':str(fake('sta'))}
   run=subprocess.run(['bash',str(w/'run.sh'),str(a.qsys_root.resolve())],env=env,capture_output=True,text=True,cwd=w)
   assert bool(run.returncode)==bad,(run.returncode,run.stdout,run.stderr)
   assert (w/NAME_R2/'fit.executed').exists()!=bad
   assert (w/NAME_R2/'sta.executed').exists()!=bad
   assert (w/RESULT).exists()
   if not bad:assert (w/'map-gate.json').read_bytes()==expected
   with tarfile.open(w/RESULT,'r:gz') as t:
    names=t.getnames();assert any(n.endswith(NAME_R2+'-Evidence.tar.gz') for n in names)
    assert any(n.endswith(FIT+'-Evidence.tar.gz') for n in names)!=bad
  print('PASS fresh exact Map -> Fit -> STA, same exact gate, rejected missing retention')
if __name__=='__main__':main()

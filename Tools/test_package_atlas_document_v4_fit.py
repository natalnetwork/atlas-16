"""Run exact Map gate and local Fitter/STA sequencing with fake tools; no Quartus here."""
import argparse,hashlib,os,subprocess,tempfile,zipfile,sys,json
from pathlib import Path
from review_atlas_document_v4_map import get_evidence
from package_atlas_document_v4_map import OUTDIR,REV,NAME_R2
from test_review_atlas_document_v4_map import archive

def main():
 p=argparse.ArgumentParser();p.add_argument('map_archive',type=Path);p.add_argument('map_kit',type=Path);p.add_argument('qsys_root',type=Path);a=p.parse_args()
 try:from package_atlas_document_v4_fit import package,NAME,RESULT
 except ImportError:raise AssertionError('exact retained document-v4 fit gate missing') from None
 rows=get_evidence(a.map_archive)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);fit=d/'fit.zip';package(a.map_archive,a.map_kit,fit)
  with zipfile.ZipFile(fit) as z:
   assert all(not n.endswith(('.sof','.rbf','.v','.sv')) for n in z.namelist());z.extractall(d)
  script=d/NAME/'fit.sh'
  def make_project(name):
   w=d/name;w.mkdir()
   with zipfile.ZipFile(a.map_kit) as z:
    for n in z.namelist():
     assert n.startswith(NAME_R2+'/');dest=w/n[len(NAME_R2)+1:];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(n))
   subprocess.run([sys.executable,str(w/'copy_qsys.py'),str(a.qsys_root.resolve())],cwd=w,check=True,capture_output=True)
   (w/OUTDIR).mkdir();(w/'evidence').mkdir()
   for n,b in rows.items():
    if n.startswith(REV+'.'):dest=w/OUTDIR/n
    elif n.startswith('post-'):dest=w/'evidence'/n
    elif n.startswith('handoff/'):continue
    else:dest=w/n
    dest.write_bytes(b)
   return w
  def fake(name,rc,mutate=False):
   f=d/name;call=('--read_settings_files=on --write_settings_files=off '+REV+' -c '+REV) if name=='fit' else REV+' -c '+REV
   f.write_text('#!/bin/bash\nset -eu\n[[ "$*" == '+repr(call)+' ]]\ntouch '+name+'.executed\n'+('echo CHANGED >> '+REV+'.qsf\n' if mutate else '')+'printf fixture > '+OUTDIR+'/'+REV+'.'+name+'.summary\nexit '+str(rc)+'\n');f.chmod(0o755);return f
  for fr,sr,mutate in ((0,0,False),(7,0,False),(0,9,False),(0,0,True)):
   w=make_project(f'run-{fr}-{sr}-{mutate}');env={**os.environ,'QUARTUS_FIT':str(fake('fit',fr,mutate)),'QUARTUS_STA':str(fake('sta',sr))}
   run=subprocess.run(['bash',str(script),str(w)],env=env,capture_output=True,text=True)
   assert run.returncode==(fr or sr or (3 if mutate else 0)),(run.returncode,run.stdout,run.stderr)
   assert (w/'fit.executed').exists() and (w/'sta.executed').exists()==(fr==0 and not mutate)
   out=w/RESULT;assert out.is_file();original=hashlib.sha256(out.read_bytes()).digest()
   run=subprocess.run(['bash',str(script),str(w)],env=env,capture_output=True,text=True)
   assert run.returncode and hashlib.sha256(out.read_bytes()).digest()==original
  for changed in (REV+'.qsf','QSYS-SHA256SUMS','map.log',OUTDIR+'/'+REV+'.map.rpt','evidence/post-source-check.log'):
   w=make_project('alter-'+changed.replace('/','_'));(w/changed).write_bytes(b'changed')
   run=subprocess.run(['bash',str(script),str(w)],capture_output=True,text=True,env={**os.environ,'QUARTUS_FIT':str(fake('fit',0)),'QUARTUS_STA':str(fake('sta',0))})
   assert run.returncode and not (w/'fit.executed').exists(),(changed,run.stdout,run.stderr)
  bad=dict(rows);bad[REV+'.map.rpt']=b'Analysis & Synthesis report\n';ev=d/'map-bad.tar.gz';archive(ev,bad)
  try:package(ev,a.map_kit,d/'must-not-exist.zip')
  except ValueError:pass
  else:raise AssertionError('Map with missing ROM retention passed gate')
  print('PASS 4 gated Fitter sequences including post-Fit hash loss, 5 altered inputs, nonretained Map refusal')
if __name__=='__main__':main()

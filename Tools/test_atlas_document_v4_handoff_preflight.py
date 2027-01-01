"""Read-only bounded HPS handoff inventory, no tool execution or boot inference."""
import os,tempfile,hashlib,zipfile
from pathlib import Path
try:from atlas_document_v4_handoff_preflight import collect,review,TOP,QSYS,REV
except ImportError:raise AssertionError('missing handoff preflight') from None

def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);p=d/'project';p.mkdir();(p/'rtl').mkdir();(p/'qsys').mkdir()
  (p/'qsys'/(QSYS+'.qsys')).write_text('Qsys fixture');(p/'qsys'/(QSYS+'.sopcinfo')).write_text('sopc fixture');(p/'rtl'/(TOP+'.sv')).write_text('source fixture');(p/(REV+'.qpf')).write_text('qpf fixture');(p/(REV+'.qsf')).write_text('qsf fixture')
  pins={str(x.relative_to(p)):hashlib.sha256(x.read_bytes()).hexdigest() for x in p.rglob('*') if x.is_file()}
  gate={'revision':REV,'physical_access_allowed':False,'fit_success':True,'pins':pins}
  # Absent handoff is an explicit finding, no speculative QTS.
  z=d/'absent.zip';r=collect(p,gate,z,tool_present=False);assert r['handoff_location'] is None and not r['boot_qualified'] and review(z,gate)==r
  h=p/'hps_isw_handoff'/('atlas_file_document_hps_hps_0');h.mkdir(parents=True);(h/'hps.xml').write_text('<hps/>');(h/'sequencer_auto.h').write_text('generated fixture');(h/'secret.txt').write_text('must not export')
  z=d/'present.zip';r=collect(p,gate,z,tool_present=True);assert r['handoff_location']=='hps_isw_handoff' and len(r['handoff_files'])==2 and r['bsp_tool_found'] and not r['boot_qualified'];assert review(z,gate)==r
  with zipfile.ZipFile(z) as x:assert all('secret' not in n for n in x.namelist())
  # A second directory or linked file is not selected silently.
  (p/'qsys'/'hps_isw_handoff'/'other').mkdir(parents=True)
  try:collect(p,gate,d/'ambiguous.zip',tool_present=True)
  except ValueError:pass
  else:raise AssertionError('ambiguous handoff accepted')
  os.rmdir(p/'qsys'/'hps_isw_handoff'/'other');os.rmdir(p/'qsys'/'hps_isw_handoff')
  (h/'linked.xml').symlink_to(h/'hps.xml')
  try:collect(p,gate,d/'link.zip',tool_present=True)
  except ValueError:pass
  else:raise AssertionError('linked input accepted')
  (h/'linked.xml').unlink()
  (p/'rtl'/(TOP+'.sv')).write_text('changed')
  try:collect(p,gate,d/'drift.zip',tool_present=True)
  except ValueError:pass
  else:raise AssertionError('changed project accepted')
  print('PASS 5 bounded exact-project handoff inventory scenarios; no boot permission')
if __name__=='__main__':main()

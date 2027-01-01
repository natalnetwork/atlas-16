#!/usr/bin/env python3
"""Build a small exact source-manifest fixture, never boot an image."""
import sys,tempfile,json,hashlib,shutil
from pathlib import Path
from stage_atlas_r9_gp_kernel import stage,check_evidence
from build_atlas_protected_kernel_candidate import validate_stage
original=Path(sys.argv[1]); m=validate_stage(original)
paths={'atlas16-source-manifest.json','drivers/fpga/Kconfig','drivers/fpga/Makefile','atlas16-protected.config','include/linux/fpga/atlas16-bridge-witness.h','include/linux/fpga/atlas16-manager-witness.h'}
paths.update('drivers/fpga/atlas16/'+n for n in m['files'])
for k in ('bridge_patch','raw_bridge_reset'):paths.update(m[k]['source_pins'])
with tempfile.TemporaryDirectory() as d:
 root=Path(d); src=root/'source';src.mkdir()
 for n in paths:
  p=src/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(original/n,p)
 assert validate_stage(src)['config_done_poll']
 # Deliberately fake test data; no real firmware or hardware operation.
 rbf=root/'fake.rbf';rbf.write_bytes(b'TEST'*400);h=hashlib.sha256(rbf.read_bytes()).hexdigest();e={'status':'r9-isolated-gp-candidate-file-only','timing_pass':True,'gp_pass':True,'qts_matches_r8':True,'physical_access_allowed':False,'rbf_size':1600,'rbf_sha256':h,'fit_evidence_sha256':'a1'*32,'assembly_evidence_sha256':'b2'*32,'source_manifest_sha256':'c3'*32}
 p=root/'test-evidence.json';p.write_text(json.dumps(e)); result=stage(src,rbf,p,root/'backup');assert result['gp_observer']['rbf_sha256']==h and validate_stage(src)==result
 for k in ('timing_pass','gp_pass','qts_matches_r8'):
  bad=dict(e);bad[k]=False
  try:check_evidence(rbf,bad)
  except ValueError:pass
  else:raise AssertionError('incomplete test evidence accepted')
 f=src/'drivers/fpga/atlas16/atlas_hps_gp_observer.c';f.write_bytes(f.read_bytes()+b'\n')
 try:validate_stage(src)
 except ValueError:pass
 else:raise AssertionError('modified GP driver accepted')
 print('PASS GP stage on small pinned fixture; source mutation and 3 incomplete evidence cases refused')

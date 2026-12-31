"""Executable mutations exercising trusted destination job boundaries."""
import os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'allow-replay': [('if(r->terminal)return FWR_TERMINAL;', 'if(0)return FWR_TERMINAL;')],
 'ignore-job-id': [('if(id!=r->job.id)return FWR_STALE_TRANSACTION;', 'if(0)return FWR_STALE_TRANSACTION;')],
 'ignore-high-water': [('if(id<=r->high_water)return FWR_STALE_TRANSACTION;', 'if(0)return FWR_STALE_TRANSACTION;')],
 'allow-guest-fwr': [('return (!r->jobs||r->executing)&&atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_EMPTY;', 'return atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_EMPTY;')],
 'allow-unpinned-save': [('if(r->jobs){result->code=FWR_ACCESS;return result->code;}', 'if(0){result->code=FWR_ACCESS;return result->code;}')],
 'skip-recovery-drain': [('int code=atlas_sup_finish(r->sup);','int code=SUP_OK;')],
 'ignore-version': [('||version!=r->job.version)return -1;', '||(version!=r->job.version&&0))return -1;')],
 'ignore-prior': [('!receipt_same(prior,&r->receipt))','!receipt_same(prior,prior))')],
}
with tempfile.TemporaryDirectory() as td:
 src=(ROOT/'Software/tools/atlas_native_doc_route.c').read_text()
 for name,edits in MUTANTS.items():
  m=src
  for old,new in edits:
   assert m.count(old)>=1,(name,old);m=m.replace(old,new,1)
  path=Path(td)/(name+'.c');path.write_text(m)
  r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_native_doc_jobs.py')],env=dict(os.environ,ATLAS_JOB_ROUTE_SOURCE=str(path)),capture_output=True,text=True,timeout=60)
  assert r.returncode!=0 and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
  print('PASS rejected mutation',name,flush=True)

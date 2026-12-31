"""Executable mutations for outer managed document service custody."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'skip-outer-finish':('route','int code=r->finish?r->finish(r->finish_context):atlas_sup_finish(r->sup);','int code=atlas_sup_finish(r->sup);'),
 'result-discard-on-failed-drain':('route','if(code==SUP_OK){OPENSSL_cleanse(&r->job,sizeof r->job);r->terminal=0;}','if(1){OPENSSL_cleanse(&r->job,sizeof r->job);r->terminal=0;}'),
 'no-actual-afge-during-save':('service','(!s->doc_running||atlas_file_hps_grant_active(s->grant))','(1||atlas_file_hps_grant_active(s->grant))'),
 'allow-terminal-pump':('service','||atlas_native_doc_job_terminal(s->doc))return SUP_DENIED;',' )return SUP_DENIED;'),
 'release-journal-before-afge':('service','atlas_file_hps_grant_finish_job(s->grant,s->supervisor):atlas_file_hps_grant_finish(s->grant,s->supervisor)','atlas_file_hps_grant_finish(s->grant,s->supervisor):atlas_file_hps_grant_finish(s->grant,s->supervisor)'),
 'release-with-job':('service','return s&&!s->owner_plan&&!atlas_native_doc_job_pending(s->doc)&&native_drain_gate(s);','return s&&!s->owner_plan&&native_drain_gate(s);'),
 'close-with-job':('service','if(atlas_native_doc_job_pending(s->doc))return SUP_DENIED;','if(0&&atlas_native_doc_job_pending(s->doc))return SUP_DENIED;'),
}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  for name,(unit,old,new) in MUTANTS.items():
   source=ROOT/'Software/tools'/('atlas_native_doc_route.c' if unit=='route' else 'atlas_file_hps_service.c');s=source.read_text();assert s.count(old)==1,(name,s.count(old))
   m=Path(td)/(name+'.c');m.write_text(s.replace(old,new,1));key='ATLAS_HPS_DOC_ROUTE_SOURCE' if unit=='route' else 'ATLAS_HPS_SERVICE_SOURCE'
   r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_file_hps_doc_service.py'),'--iverilog-root',str(a.iverilog_root.resolve())],env=dict(os.environ,**{key:str(m)}),capture_output=True,text=True,timeout=120)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout[-1000:],r.stderr[-2000:])
   print('PASS rejected managed document mutant',name,flush=True)

"""Compiling faults must not defeat exact pre-withdrawal idle proof."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'Software/tools/atlas_file_supervisor.c'
MUTANTS={
 'no-live-proof':('if(!live(s)||!step(s,SUP_SNAPSHOT,0,0,&q)||!phase(s,&q,SUP_IDLE,s->last_id,0,0,0)||!live(s))','if(!step(s,SUP_SNAPSHOT,0,0,&q)||!phase(s,&q,SUP_IDLE,s->last_id,0,0,0))'),
 'no-idle-proof':('if(!live(s)||!step(s,SUP_SNAPSHOT,0,0,&q)||!phase(s,&q,SUP_IDLE,s->last_id,0,0,0)||!live(s))','if(!live(s)||!step(s,SUP_SNAPSHOT,0,0,&q)||!live(s))'),
 'allow-pump-after-prepare':('if(!s->active||s->finish_prepared)return SUP_DENIED;','if(!s->active)return SUP_DENIED;'),
 'allow-second-prepare':('if(!s->active||s->faulted||s->drained||s->finish_prepared)return SUP_DENIED;','if(!s->active||s->faulted||s->drained)return SUP_DENIED;'),
 'ignore-prepared-delivery':('if(s->active&&!s->faulted&&!s->drained&&!s->finish_prepared){','if(s->active&&!s->faulted&&!s->drained){'),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  for name,(old,new) in MUTANTS.items():
   t=src.read_text();assert t.count(old)==1,(name,t.count(old))
   dst=Path(td)/(name+'.c');dst.write_text(t.replace(old,new,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_file_supervisor_prepare_finish.py'),'--iverilog-root',str(a.iverilog_root.resolve())],env=dict(os.environ,ATLAS_SUP_SOURCE=str(dst)),text=True,capture_output=True,timeout=120)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout[-700:],r.stderr[-1800:])
   print('PASS compiling pre-withdrawal mutant rejected',name,flush=True)
if __name__=='__main__':main()

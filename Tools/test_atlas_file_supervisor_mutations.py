"""Reject compiling supervisor regressions with corresponding real RTL tests."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
from test_atlas_file_rpc import ROOT
MUTANTS={
 'startup-without-drain':('s->active||!s->drained||s->faulted','s->active||s->faulted','exact_write_rebind'),
 'unproved-readback':('!step(s,SUP_SNAPSHOT,0,0,&r)||!quiet(&r))return false;', 'false)return false;','unproved_startup_drain'),
 'ignore-tag':('return same(&r->tag,&s->ingress)&&r->armed&&!r->rejected&&','return (void)s,r->armed&&!r->rejected&&','wrong_captured_lease'),
 'ignore-count':('r->host_words==host&&','(host<=282u)&&','wrong_capture_count'),
 'skip-live-before-backend':('if(ok)ok=live(s)&&atlas_durable_exchange','if(ok)ok=atlas_durable_exchange','owner_loss_after_capture_before_save'),
 'skip-live-after-backend':('output,sizeof output)==0&&live(s);','output,sizeof output)==0;','owner_loss_while_real_save'),
 'skip-live-after-publish':('step(s,SUP_PUBLISH,id,0,&r)&&phase(s,&r,SUP_READY,id,0,62,0)&&live(s);','step(s,SUP_PUBLISH,id,0,&r)&&phase(s,&r,SUP_READY,id,0,62,0);','owner_loss_while_publish'),
 'skip-fault-recovery':('(!s->active||s->faulted)&&j.phase!=AJ_CLEAR','!s->active&&j.phase!=AJ_CLEAR','lost_publish_explicit_recovery'),
 'skip-restart-recovery':('(!s->active||s->faulted)&&j.phase!=AJ_CLEAR','s->faulted&&j.phase!=AJ_CLEAR','restart_retains_resolved_evidence'),
 'ignore-unacknowledged-shutdown':('!phase(s,&q,SUP_IDLE,s->last_id,0,0,0)','false','unacknowledged_publish_shutdown'),
 'clock-rollback':('now<s->last_ms||now-s->last_progress>s->idle_ms','now-s->last_progress>s->idle_ms','clock_rollback_and_idle_expiry'),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',type=Path,required=True);a=p.parse_args()
 source=(ROOT/'Software/tools/atlas_file_supervisor.c').read_text()
 test=ROOT/'Tools/test_atlas_file_supervisor.py';cmd=[sys.executable,str(test),'--iverilog-root',str(a.iverilog_root.resolve()),'--case']
 with tempfile.TemporaryDirectory() as td:
  for name,(old,new,case) in MUTANTS.items():
   assert source.count(old)==1,(name,source.count(old))
   base=subprocess.run([*cmd,case],capture_output=True,text=True,timeout=60)
   assert base.returncode==0,(name,base.stdout,base.stderr)
   path=Path(td)/(name+'.c');path.write_text(source.replace(old,new,1))
   r=subprocess.run([*cmd,case],env=os.environ|{'ATLAS_SUP_SOURCE':str(path)},capture_output=True,text=True,timeout=60)
   assert r.returncode!=0 and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr and 'error:' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name,case,flush=True)
 print('PASS',len(MUTANTS),'compiling regressions rejected',flush=True)
if __name__=='__main__':main()

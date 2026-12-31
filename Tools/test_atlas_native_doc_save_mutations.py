"""Executable fault mutations on the private native document saver."""
import os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 src=ROOT/'Software/tools/atlas_file_supervisor.c';text=src.read_text()
 mutations={
  'ignore-transport-race': [('if(!doc_idle(s))return false;', 'if(!s->active)return false;'),('        doc_idle(s)&&!memcmp(out,"AFR1",4)', '        !memcmp(out,"AFR1",4)')],
  'lose-commit-uncertainty': [('out->outcome=commit_attempted?FWR_UNKNOWN:FWR_NONE;', 'out->outcome=FWR_NONE;')],
  'unknown-not-fenced': [('*out=terminal;(void)fence(s);goto done;', '*out=terminal;goto done;')],
  'wrong-block-offset': [('tx,pos,NULL,bytes+pos,n,r,&attempted)', 'tx,0,NULL,bytes+pos,n,r,&attempted)')],
  'no-expiry': [('if(now<s->last_ms||now-s->last_progress>s->idle_ms||!doc_idle(s)||', 'if(!doc_idle(s)||')],
  'skip-delivery-gate': [('if(!atlas_sup_doc_delivery_idle(s)){','if(!s->active){')],
 }
 with tempfile.TemporaryDirectory() as td:
  for name,edits in mutations.items():
   code=text
   for old,new in edits:
    assert code.count(old)==1,(name,old);code=code.replace(old,new,1)
   f=Path(td)/(name+'.c');f.write_text(code)
   run=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_native_doc_save.py')],env=dict(os.environ,ATLAS_SAVE_SUP_SOURCE=str(f)),capture_output=True,text=True,timeout=60)
   assert run.returncode!=0 and 'AssertionError' in run.stderr and 'CalledProcessError' not in run.stderr,(name,run.stdout,run.stderr)
   print('PASS rejected executable mutation',name,flush=True)
if __name__=='__main__':main()

"""Compile independent nonce/lifecycle boundary faults; no physical access."""
import argparse,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'reset-nonce-on-rebind':('c->ingress=*g;c->receipt=*r;return 0; /* NEVER reset nonce */','c->ingress=*g;c->receipt=*r;c->nonce=0;return 0;'),
 'skip-initial-fresh-proof':('||!a.fresh_reset||!a.withdrawn','||!a.withdrawn'),
 'skip-rebind-drain':('if(!a.withdrawn||!a.host_drained||!a.cpu_drained||','if(!a.withdrawn||'),
 'skip-before-after-proof':('&&life_active(c);','&&(life_active(c)||1);'),
 'accept-other-reset':('!proof(&c->lifetime,&a)||a.reset_generation!=c->reset_generation','!proof(&c->lifetime,&a)'),
 'allow-dead-rebind':('!c->managed||c->busy||c->dead||!g','!c->managed||c->busy||!g'),
}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args();source=ROOT/'Software/tools/atlas_native_doc_witness_client.c';s=source.read_text()
 with tempfile.TemporaryDirectory() as td:
  for name,(old,new) in MUTANTS.items():
   assert s.count(old)==1,(name,s.count(old));m=Path(td)/(name+'.c');m.write_text(s.replace(old,new,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_native_doc_witness_lifetime.py'),'--iverilog-root',str(a.iverilog_root.resolve()),'--source',str(m)],capture_output=True,text=True,timeout=60)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout[-1000:],r.stderr[-1200:])
   print('PASS rejected lifecycle mutant',name,flush=True)

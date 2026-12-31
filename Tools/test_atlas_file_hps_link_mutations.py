"""Reject compiling C AFSM adapter regressions using actual C/RTL."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
from test_atlas_file_hps_bridge import HERE,ROOT
MUTANTS={
 'skip-stop':('if(!wr(l,STOP,1))return false;','if(false)return false;','normal'),
 'skip-consistency':('memcmp(a,b,sizeof a)||','', 'changed_snapshot_word'),
 'ignore-sequence':('a[0]!=seq||','', 'wrong_snapshot_seq'),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 src=(ROOT/'Software/tools/atlas_file_hps_link.c').read_text();cmd=[sys.executable,str(HERE/'test_atlas_file_hps_link.py'),'--iverilog-root',str(a.iverilog_root.resolve()),'--ratio','3','5','--case']
 with tempfile.TemporaryDirectory() as td:
  for name,(old,new,case) in MUTANTS.items():
   assert src.count(old)==1,(name,src.count(old))
   base=subprocess.run([*cmd,case],capture_output=True,text=True,timeout=60);assert base.returncode==0,(base.stdout,base.stderr)
   file=Path(td)/(name+'.c');file.write_text(src.replace(old,new,1))
   r=subprocess.run([*cmd,case],env=os.environ|{'ATLAS_HPS_LINK_SOURCE':str(file)},capture_output=True,text=True,timeout=60)
   assert r.returncode!=0 and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr and 'error:' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name,flush=True)
 print('PASS',len(MUTANTS),'compiling regressions rejected')
if __name__=='__main__':main()

"""Reject compiling AFSM bridge protocol/authority regressions."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
from test_atlas_file_hps_bridge import HERE,ROOT
MUTANTS={
 'wrong-ack':('&&avs_writedata==h_reply[255:224]',''),
 'stale-command-sequence':('&&stage_seq==seq_next',''),
 'premature-drain':('wire bridge_quiet=h_idle&&d_drain_return[1]','wire bridge_quiet=h_up&&d_drain_return[1]'),
 'owner-tag':('wire permitted=auth&&!d_stop&&owner_match;','wire permitted=auth&&!d_stop;'),
 'stop-without-withdrawal':('wire revoke=d_stop||!auth','wire revoke=!auth'),
 'unrecovered-arm':('permitted&&owner_recovered&&e_id','permitted&&e_id'),
}
# This mutant also removes the independent RTL recovery input guard,
# otherwise the transport's redundant defense correctly still refuses.
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 src=(ROOT/'Hardware/atlas_file_hps_bridge.sv').read_text();cmd=[sys.executable,str(HERE/'test_atlas_file_hps_bridge.py'),'--iverilog-root',str(a.iverilog_root.resolve()),'--ratio','3','5']
 baseline=subprocess.run(cmd,capture_output=True,text=True,timeout=60);assert baseline.returncode==0,(baseline.stdout,baseline.stderr)
 with tempfile.TemporaryDirectory() as td:
  for name,(old,new) in MUTANTS.items():
   assert src.count(old)==1,(name,src.count(old))
   text=src.replace(old,new,1)
   if name=='unrecovered-arm':text=text.replace('.trusted_recovered(owner_recovered)','.trusted_recovered(1\'b1)')
   file=Path(td)/(name+'.sv');file.write_text(text)
   r=subprocess.run(cmd,env=os.environ|{'ATLAS_BRIDGE_SOURCE':str(file)},capture_output=True,text=True,timeout=60)
   assert r.returncode!=0 and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name,flush=True)
 print('PASS',len(MUTANTS),'compiling regressions rejected')
if __name__=='__main__':main()

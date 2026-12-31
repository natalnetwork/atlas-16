"""Compiling DOS2u omissions caught by actual native CPU tests."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'owner-binding':('(ACTIVE,AUTH_OWNER),','', 'owner'),
 'grant-binding':('(3254,1),','','no-grant'),
 'arm-guard':('SAVE_D,SAVE_PAGE,ARM,PENDING','SAVE_D,SAVE_PAGE,PENDING','armed'),
 'marker-guard':('+check_ne(MARK,2,TRAP)','', 'wrong-marker'),
 'name-validation':('+name_check()','', 'lowercase'),
 'size-validation':('+max32(START+2,BAD)','', 'oversize-file'),
 'publish-before-data':("s+=move([START,START+1,START+2,START+3]","s+=put(JOB,1)+put(MARK,PREPARED)+move([START,START+1,START+2,START+3]",'normal'),
 'publish-scope':("scope()+irq('PUBLISH')+",'', 'publish-owner'),
 'descriptor-revoke':('clear(*range(OP,PENDING))+scrub_loop','scrub_loop','normal'),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--mutation');a=p.parse_args()
 src=(ROOT/'Tools/atlas_atx3_file_begin.py').read_text()
 base=[sys.executable,str(ROOT/'Tools/test_atlas_atx3_file_begin_rtl.py'),'--font',str(a.font.resolve()),'--iverilog-root',str(a.iverilog_root.resolve())]
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after,case) in MUTANTS.items():
   if a.mutation and name!=a.mutation:continue
   assert src.count(before)==1,(name,src.count(before))
   cmd=base+['--case',case]
   ref=subprocess.run(cmd,capture_output=True,text=True,timeout=170)
   assert ref.returncode==0 and 'PASS DOS2u' in ref.stdout,(name,ref.stdout,ref.stderr)
   file=Path(td)/(name+'.py');file.write_text(src.replace(before,after,1))
   r=subprocess.run(cmd,env=os.environ|{'ATLAS_APP_BEGIN_SOURCE':str(file)},capture_output=True,text=True,timeout=170)
   assert r.returncode!=0 and 'FATAL:' in r.stdout,(name,r.stdout,r.stderr)
   print('REJECT',name,next(x for x in r.stdout.splitlines() if 'FATAL:' in x),flush=True)
 print('PASS compiling typed BEGIN mutations',flush=True)
if __name__=='__main__':main()

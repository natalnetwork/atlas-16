"""Compiling native handoff omissions rejected by actual app/AFSB/C-peer tests."""
import argparse,os,subprocess,sys,tempfile,concurrent.futures
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'double-echo':("s+=''.join(branch_equal(a,b,LOST) for a,b in zip(range(ECHO+2,ECHO+8),range(BOOT,EPOCH+2)))","s+=''",'normal'),
 'descriptor-binding':("+same_stage().replace('@'+TRAP+'\\n','@'+LOST+'\\n')","",'descriptor-fault'),
 'early-arm':("put(BSTATE,1)+label('DOS2W_ARM')+put(ARM,1)","put(ARM,1)+put(BSTATE,1)+label('DOS2W_ARM')",'normal'),
 'reply-name':("+''.join(branch_equal(a,b,TRAP) for a,b in zip(range(4424,4432),range(BNAME,BNAME+8)))","",'receipt-fault'),
 'retain-uncertainty':("label('DOS2W_REPLY_BAD')+put(BSTATE,3)+put(BLOCAL,3)","label('DOS2W_REPLY_BAD')+put(BLOCAL,3)",'corrupt-reply'),
 'owner-revoke':("a+check_ne(BSTATE,0,TRAP)+clear(BLOCAL,BCODE)","a+clear(BLOCAL,BCODE)",'exit-blocked'),
 'mode-change':("('SHELL_APP_TOGGLE','BP_PHASE_ENTER','SHELL_DESKTOP','GFX_DEMO_DRAW')","('BP_PHASE_ENTER','SHELL_DESKTOP','GFX_DEMO_DRAW')",'toggle-blocked'),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--case');p.add_argument('--workers',type=int,default=3);a=p.parse_args()
 src=(ROOT/'Tools/atlas_atx3_file_begin_dispatch.py').read_text()
 base=[sys.executable,str(ROOT/'Tools/test_atlas_atx3_file_begin_transport.py'),'--font',str(a.font.resolve()),'--iverilog-root',str(a.iverilog_root.resolve())]
 with tempfile.TemporaryDirectory() as td:
  def check(pair):
   name,(before,after,case)=pair
   assert src.count(before)==1,(name,src.count(before))
   cmd=base+['--case',case]
   ref=subprocess.run(cmd,capture_output=True,text=True,timeout=240)
   assert ref.returncode==0 and f'PASS DOS2w {case}' in ref.stdout,(name,ref.stdout[-2000:],ref.stderr[-2000:])
   m=Path(td)/(name+'.py');m.write_text(src.replace(before,after,1))
   r=subprocess.run(cmd,env=os.environ|{'ATLAS_APP_DISPATCH_SOURCE':str(m)},capture_output=True,text=True,timeout=240)
   alltext=r.stdout+r.stderr
   assert r.returncode!=0 and 'actual START+owner proof and C bind' in r.stdout and ('FATAL:' in alltext or 'AssertionError' in alltext),(name,r.stdout[-2000:],r.stderr[-2000:])
   print('REJECT',name,flush=True)
  selected=[pair for pair in MUTANTS.items() if not a.case or pair[0]==a.case]
  with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:list(pool.map(check,selected))
 print('PASS compiling native BEGIN dispatch mutations',flush=True)
if __name__=='__main__':main()

"""Compiling native dispatcher omissions, each with a passing linked control."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'render-hook':("c=replace_once(c,boundary,boundary.replace('@KEY_POLL\\n','@DOS2Q_APP_REQUEST\\n'))","c=replace_once(c,boundary,boundary)",'normal'),
 'lease-gate':("+'@3254\\nD=M-1\\n@KEY_POLL\\nD;JNE\\n'",'','no-lease'),
 'autonomous-resume':("label(PENDING)+jump(RESUME))","label(PENDING)+jump(PENDING))",'normal'),
 'actual-return':("label('DOS2K_DONE')+jump('KEY_POLL'))","label('DOS2K_DONE')+jump('DOS2K_DONE'))",'normal'),
 'stalled-time-bound':("page=replace_once(page,wait,watchdog+wait)","page=replace_once(page,wait,wait)",'watchdog'),
 'last-tick-refresh':("+move([NOW_LO,NOW_HI],[LAST_LO,LAST_HI])+clear(STALE)", "+clear(STALE)",'watchdog-after-tick')
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--font',required=True,type=Path);p.add_argument('--mutation');a=p.parse_args()
 src=(ROOT/'Tools/atlas_dos_file_dispatch.py').read_text()
 cmd=[sys.executable,str(ROOT/'Tools/test_atlas_file_dispatch.py'),'--iverilog-root',str(a.iverilog_root.resolve()),'--font',str(a.font.resolve()),'--case']
 with tempfile.TemporaryDirectory() as td:
  for name,(old,new,case) in MUTANTS.items():
   if a.mutation and a.mutation!=name:continue
   assert src.count(old)==1,(name,src.count(old))
   base=subprocess.run([*cmd,case],capture_output=True,text=True,timeout=180);assert base.returncode==0,(name,base.stdout,base.stderr)
   file=Path(td)/(name+'.py');file.write_text(src.replace(old,new,1))
   z=subprocess.run([*cmd,case],env=os.environ|{'ATLAS_DISPATCH_SOURCE':str(file)},capture_output=True,text=True,timeout=180)
   assert z.returncode!=0 and 'AssertionError' in z.stderr and 'CalledProcessError' not in z.stderr and 'SyntaxError' not in z.stderr,(name,z.stdout,z.stderr)
   # A timing or state assertion from an actual linked candidate is required.
   # Module-load or linker exceptions are not mutation evidence.
   evidence={
     'render-hook':'actual render boundary must submit',
     'lease-gate':"assert (rr['data']==0xdead)",
     'autonomous-resume':"assert r['result']==expected",
     'actual-return':"assert after['returns']==counts['returns']+1",
     'stalled-time-bound':"assert after['watchdog']-before['watchdog']==4",
     'last-tick-refresh':"'result': 4"
   }[name]
   assert evidence in z.stderr,(name,evidence,z.stdout,z.stderr)
   print('REJECT',name,flush=True)
 print('PASS compiling native dispatch mutations',flush=True)
if __name__=='__main__':main()

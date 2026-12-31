"""Reject compiling omissions from the actual banked async candidate."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'pending-marker':('+check_ne(RESULT,4,TRAP)','', 'wrong-marker'),
 'caller-selector':('+branch_equal(SELECTOR,SAVE_PAGE,TRAP)','', 'wrong-selector'),
 'timer-disabled':('init+timer_guard(BAD)','init','disabled-timer'),
 'deadline':('@{MAX_TICKS}\nD=D-A\n@{FAIL}\nD;JGE\n','@{MAX_TICKS}\nD=D-A\n','expiry'),
 'high-time':('(DOS2O_NOT_WRAPPED)\n@{NOW_HI}\nD=M\n@{START_HI}\nD=D-M\n@{FAIL}\nD;JNE',
              '(DOS2O_NOT_WRAPPED)\n@{NOW_HI}\nD=M\n@{START_HI}\nD=D-M','high-jump'),
 'negative-budget':("+f'@{WAIT}\\nD=M\\n@{FAIL}\\nD;JLE\\n'",'','negative-budget'),
 'owner-recheck':('label(POLL)+recheck+timer_guard(FAIL)','label(POLL)+timer_guard(FAIL)','wrong-owner')
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--font',required=True,type=Path);a=p.parse_args()
 src=(ROOT/'Tools/atlas_dos_async_wait.py').read_text();cmd=[sys.executable,str(ROOT/'Tools/test_atlas_file_async_wait.py'),'--iverilog-root',str(a.iverilog_root.resolve()),'--font',str(a.font.resolve()),'--case']
 with tempfile.TemporaryDirectory() as td:
  for name,(old,new,case) in MUTANTS.items():
   assert src.count(old)==1,(name,src.count(old))
   base=subprocess.run([*cmd,case],capture_output=True,text=True,timeout=100);assert base.returncode==0,(name,base.stdout,base.stderr)
   file=Path(td)/(name+'.py');file.write_text(src.replace(old,new,1))
   z=subprocess.run([*cmd,case],env=os.environ|{'ATLAS_ASYNC_SOURCE':str(file)},capture_output=True,text=True,timeout=100)
   assert z.returncode!=0 and 'AssertionError' in z.stderr and 'CalledProcessError' not in z.stderr and 'SyntaxError' not in z.stderr,(name,z.stdout,z.stderr)
   print('REJECT',name,flush=True)
 print('PASS',len(MUTANTS),'compiling regressions rejected',flush=True)
if __name__=='__main__':main()

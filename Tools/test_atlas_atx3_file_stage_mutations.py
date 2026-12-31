"""Compiling stage omissions against real linked CPU application events."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'length-cap':("require_range(LENGTH,512,'DOS2S_BAD')","''",'oversize','source immutable'),
 'odd-tail':("M=D&M\\n'+label('DOS2S_WHOLE')","M=M\\n'+label('DOS2S_WHOLE')",'odd','exact private captured or scrubbed stage bytes'),
 'owner-scope':("+branch_equal(ACTIVE,AUTH_OWNER,TRAP)","",'owner','scope denies before payload'),
 'commit-owner':("+branch_equal(OWNER,ACTIVE,TRAP)","",'commit-owner','owner fault before state/marker publication'),
 'failure-scrub':("+scrub_loop(START,END,'DOS2S_SCRUB_DATA')","",'failed-event','exact private captured or scrubbed stage bytes'),
 'stale-launch':("@3612\\nD=M\\n@DOS_OWNER_AFTER_BEGIN\\nD=D-A\\n@{TRAP}\\nD;JEQ\\n","",'stale-launch','stale launch traps before modifying new file data'),
 'next-event-block':("@A3E_UNSUPPORTED\\nD;JNE\\n@2785","@A3E_UNSUPPORTED\\nD=D\\n@2785",'even','unconsumed stage blocks next event'),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--mutation');a=p.parse_args()
 src=(ROOT/'Tools/atlas_atx3_file_stage.py').read_text()
 base=[sys.executable,str(ROOT/'Tools/test_atlas_atx3_file_stage_rtl.py'),'--font',str(a.font.resolve()),'--iverilog-root',str(a.iverilog_root.resolve())]
 with tempfile.TemporaryDirectory() as td:
  for name,(old,new,case,message) in MUTANTS.items():
   if a.mutation and a.mutation!=name:continue
   assert src.count(old)==1,(name,src.count(old))
   cmd=base+['--case',case]
   z=subprocess.run(cmd,capture_output=True,text=True,timeout=140);assert z.returncode==0 and 'PASS DOS2s' in z.stdout,(name,z.stdout,z.stderr)
   file=Path(td)/(name+'.py');file.write_text(src.replace(old,new,1))
   z=subprocess.run(cmd,env=os.environ|{'ATLAS_STAGE_SOURCE':str(file)},capture_output=True,text=True,timeout=140)
   assert z.returncode!=0 and 'FATAL:' in z.stdout and message in z.stdout,(name,message,z.stdout,z.stderr)
   print('REJECT',name,message,flush=True)
 print('PASS compiling application stage mutations',flush=True)
if __name__=='__main__':main()

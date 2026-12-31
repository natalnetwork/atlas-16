"""Compiling DOS2t omissions must fail actual CPU/overlay assertions."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'entry-stage-guard':('F.STATE,F.HANDLE,F.OWN,F.OWNER,F.BANK_BUSY,*range(MARK,ROLE+1)','F.STATE,F.HANDLE,F.OWN,F.OWNER,F.BANK_BUSY',10),
 'entry-caller':("label('GFX_DEMO_DRAW')+caller()+nonzero","label('GFX_DEMO_DRAW')+nonzero",25),
 'saved-selector-inverse':("+f'@{SAVE_D}\\nD=M\\n@{SAVE_PAGE}\\nD=D+M\\nD=D+1\\n@{TRAP}\\nD;JNE\\n'","",11),
 'page-role-guard':('+check_ne(EVENT,EV,TRAP)','',13),
 'page-scope':("token()+caller()+scope(TRAP)+irq('PAGE',TRAP)","token()+caller()+irq('PAGE',TRAP)",12),
 'return-scope':("token()+caller()+scope(TRAP)+irq('RETURN',TRAP)","token()+caller()+irq('RETURN',TRAP)",16),
 'return-irq':("+scope(TRAP)+irq('RETURN',TRAP)","+scope(TRAP)",20),
 'restore-readback':("f'M=D\\nD=M\\n@{SAVE_PAGE}\\nD=D-M\\n@{TRAP}\\nD;JNE\\n'","f'M=D\\nD=M\\n@{SAVE_PAGE}\\nD=D-M\\n@{TRAP}\\nD=D\\n'",21),
 'scratch-clear':('clear(*SCRATCH)+jump','clear(SAVE_PAGE,EVENT,GATE_BUSY)+jump',0),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--mutation');a=p.parse_args()
 src=(ROOT/'Tools/atlas_dos_scene_bank.py').read_text()
 base=[sys.executable,str(ROOT/'Tools/test_atlas_dos_scene_bank_rtl.py'),'--font',str(a.font.resolve()),'--iverilog-root',str(a.iverilog_root.resolve())]
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after,kind) in MUTANTS.items():
   if a.mutation and name!=a.mutation:continue
   assert src.count(before)==1,(name,src.count(before))
   cmd=base+['--kind',str(kind)]
   control=subprocess.run(cmd,capture_output=True,text=True,timeout=170)
   assert control.returncode==0 and 'PASS DOS2t scene RTL' in control.stdout,(name,control.stdout,control.stderr)
   file=Path(td)/(name+'.py');file.write_text(src.replace(before,after,1))
   result=subprocess.run(cmd,env=os.environ|{'ATLAS_DOS_SCENE_SOURCE':str(file)},capture_output=True,text=True,timeout=170)
   assert result.returncode!=0 and 'FATAL:' in result.stdout,(name,result.stdout,result.stderr)
   print('REJECT',name,next(x for x in result.stdout.splitlines() if 'FATAL:' in x),flush=True)
 print('PASS compiling scene gate mutations',flush=True)
if __name__=='__main__':main()

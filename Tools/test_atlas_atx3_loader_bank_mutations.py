"""Compiling cold loader bank omissions with actual linked CPU controls."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'entry-scope':("label('ATX3_LOAD')+scope()+nonzero","label('ATX3_LOAD')+nonzero",4,"invalid entry never switches bank"),
 'entry-irq':("c+=irq_guard('ENTRY')+move","c+=move",7,"invalid entry never switches bank"),
 'saved-page-inverse':("+f'@{SAVE_D}\\nD=M\\n@{SAVE_PAGE}\\nD=D+M\\nD=D+1\\n@{TRAP}\\nD;JNE\\n'","",9,"restore exact prior selector"),
 'event-guard':("+check_ne(EVENT,EV,TRAP)","",12,"copy only in exclusive loader bank"),
 'return-scope':("label('DOS2R_LOADER_RETURN')+token_guard()+scope()+irq_guard","label('DOS2R_LOADER_RETURN')+token_guard()+irq_guard",11,"fault must trap before shell acceptance"),
 'restore-readback':("M=D\\nD=M\\n@{SAVE_PAGE}\\nD=D-M\\n@{TRAP}\\nD;JNE\\n'","M=D\\nD=M\\n@{SAVE_PAGE}\\nD=D-M\\n@{TRAP}\\nD=D\\n'",2,"fault must trap before shell acceptance"),
 'scratch-drain':("clear(GATE_BUSY,EVENT,SAVE_PAGE,SAVE_D)","clear(GATE_BUSY,EVENT,SAVE_PAGE)",0,"exclusive scratch drained"),
 'busy-guard':("check_ne(GATE_BUSY,BUSY,TRAP)+check_ne","check_ne",13,"fault must trap before shell acceptance"),
 'return-irq':("token_guard()+scope()+irq_guard('RETURN')","token_guard()+scope()",14,"fault must trap before shell acceptance"),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--mutation');a=p.parse_args()
 src=(ROOT/'Tools/atlas_atx3_loader_bank.py').read_text()
 base=[sys.executable,str(ROOT/'Tools/test_atlas_atx3_loader_bank.py'),'--font',str(a.font.resolve()),'--iverilog-root',str(a.iverilog_root.resolve())]
 with tempfile.TemporaryDirectory() as td:
  for name,(old,new,case,message) in MUTANTS.items():
   if a.mutation and a.mutation!=name:continue
   assert src.count(old)==1,(name,src.count(old))
   cmd=base+(['--faults','--only',str(case)] if case else ['--short'])
   control=subprocess.run(cmd,capture_output=True,text=True,timeout=170)
   assert control.returncode==0 and 'PASS DOS2r' in control.stdout,(name,control.stdout,control.stderr)
   file=Path(td)/(name+'.py');file.write_text(src.replace(old,new,1))
   z=subprocess.run(cmd,env=os.environ|{'ATLAS_LOADER_SOURCE':str(file)},capture_output=True,text=True,timeout=170)
   assert z.returncode!=0 and 'FATAL:' in z.stdout and message in z.stdout,(name,message,z.stdout,z.stderr)
   print('REJECT',name,message,flush=True)
 print('PASS compiling native loader mutations',flush=True)
if __name__=='__main__':main()

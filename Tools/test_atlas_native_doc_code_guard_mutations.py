"""Compiling code-guard faults must be detected by real RTL checks."""
import argparse,subprocess,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'Hardware/atlas_native_doc_code_guard.sv'
MUTANTS={
 'no-lock-before-compare':('if(start_lock)code_locked<=1;','if(start_lock)code_locked<=0;'),
 'bank-alias-lock':('wire retired_local_write=cpu_retire&&cpu_mem_write&&!bank_owned;','wire retired_local_write=cpu_retire&&cpu_mem_write;'),
 'nonretired-lock':('wire retired_local_write=cpu_retire&&cpu_mem_write&&!bank_owned;','wire retired_local_write=cpu_mem_write&&!bank_owned;'),
 'ignore-code-write':('assign allow_local_write=!code_locked||bank_owned||!in_code;','assign allow_local_write=1;'),
 'one-word-hole':("cpu_addr>=16'd14752", "cpu_addr>=16'd14753"),
 'owner-permission-ignored':('wire owner_withdrawn=!owner_enabled&&!grant_active&&!mailbox_armed;','wire owner_withdrawn=!grant_active&&!mailbox_armed;'),
 'reset-revives-lease':('if(reset||owner_withdrawn)','if(reset||cpu_rst||owner_withdrawn)'),
 'guest-unlocks':('if(start_lock)code_locked<=1;', "if(start_lock)code_locked<=1; if(retired_local_write&&cpu_addr==16'd3526&&cpu_wdata==0)code_locked<=0;"),
 'no-sticky-fault':('if(code_locked&&retired_local_write&&in_code)code_fault<=1;','if(code_locked&&retired_local_write&&in_code)code_fault<=0;'),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  for name,(old,new) in MUTANTS.items():
   t=src.read_text();assert t.count(old)==1
   dst=Path(td)/(name+'.sv');dst.write_text(t.replace(old,new,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_native_doc_code_guard.py'),'--iverilog-root',str(a.iverilog_root.resolve()),'--source',str(dst)],capture_output=True,text=True,timeout=30)
   assert r.returncode and 'FATAL:' in r.stdout,(name,r.stdout[-500:],r.stderr[-500:])
   print('PASS compiling code-guard mutant rejected',name)
if __name__=='__main__':main()

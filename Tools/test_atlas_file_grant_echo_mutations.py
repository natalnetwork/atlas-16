"""Directed real RTL controls reject compiling offer/authorization omissions."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'live':('wire safe_transport=live&&armed','wire safe_transport=armed'),
 'armed':('wire safe_transport=live&&armed&&','wire safe_transport=live&&'),
 'fenced':('&&armed&&!fenced&&!cpu_rst','&&armed&&!cpu_rst'),
 'boot':('wire offer_matches=transport_boot==offer_boot&&','wire offer_matches='),
 'lease':('transport_lease==offer_lease&&',''),
 'owner':('&&transport_owner==offer_owner;',';'),
 'zero_epoch':('&&offer_epoch!=0',''),
 'replay':('&&offer_matches&&fresh&&','&&offer_matches&&'),
 'replace_live':('assign install_ready=!valid&&','assign install_ready='),
 'current_tuple':('valid&&safe_transport&&matches_current','valid&&safe_transport'),
 'scope':('&&hack_plus&&native_scope&&!irq_context','&&hack_plus&&!irq_context'),
 'irq':('&&native_scope&&!irq_context&&','&&native_scope&&'),
 'dual_intent':('&&cpu_read_intent&&!cpu_write_intent','&&cpu_read_intent'),
 'lease_leak':("3'd2:cpu_rdata=boot[15:0];","3'd2:cpu_rdata=lease[15:0];"),
 'cpu_reset_history':('valid<=0;boot<=0;lease<=0;owner<=0;epoch<=0;\n   // CPU reset','valid<=0;boot<=0;lease<=0;owner<=0;epoch<=0;last_valid<=0;\n   // CPU reset'),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 src=(ROOT/'Hardware/atlas_file_grant_echo.sv').read_text()
 cmd=[sys.executable,str(ROOT/'Tools/test_atlas_file_grant_echo.py'),'--iverilog-root',str(a.iverilog_root.resolve()),'--direct-only']
 ref=subprocess.run(cmd,capture_output=True,text=True);assert ref.returncode==0 and 'PASS DOS2v grant echo' in ref.stdout
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after) in MUTANTS.items():
   assert src.count(before)==1,(name,src.count(before))
   m=Path(td)/(name+'.sv');m.write_text(src.replace(before,after,1))
   r=subprocess.run(cmd,env=os.environ|{'ATLAS_GRANT_ECHO_SOURCE':str(m)},capture_output=True,text=True)
   assert r.returncode!=0 and 'FATAL:' in r.stdout,(name,r.stdout,r.stderr)
   print('REJECT',name,flush=True)
 print('PASS compiling grant echo mutations')
if __name__=='__main__':main()

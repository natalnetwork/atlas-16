"""Compiled v3 diagnostics only: reject fabrications, legacy leaks, bypasses."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=str(a.iverilog_root.resolve());src=(ROOT/'Hardware/atlas_file_supervisor_mmio.sv').read_text()
 script=['python',str(ROOT/'Tools/test_atlas_document_supervisor_mmio.py'),'--iverilog-root',iv]
 cases=[
 ('wrong-version',"DOCUMENT_LIFETIME==1?32'd3:","DOCUMENT_LIFETIME==1?32'd2:",['--lifetime','1']),
 ('legacy-leak','19:if(DOCUMENT_LIFETIME==1)','19:if(1)',[]),
 ('bad-profile','(DOCUMENT_LIFETIME==0||(DOCUMENT_LIFETIME==1&&DOCUMENT_PROFILE==1))',"1'b1",['--lifetime','1','--profile','0']),
 ('unknown-lifetime','(DOCUMENT_LIFETIME==0||(DOCUMENT_LIFETIME==1&&DOCUMENT_PROFILE==1))',"1'b1",['--lifetime','2']),
 ('swapped-nonce','document_reset_fresh,adw_c_nonce_fresh_host,adw_h_nonce_fresh','document_reset_fresh,adw_h_nonce_fresh,adw_c_nonce_fresh_host',['--lifetime','1']),
 ('fabricated-fresh','owner_withdrawn,document_reset_fresh,',"owner_withdrawn,1'b1,",['--lifetime','1']),
 ('derived-fresh','owner_withdrawn,document_reset_fresh,','owner_withdrawn,(adw_h_nonce_fresh&&adw_c_nonce_fresh_host),',['--lifetime','1']),
 ('ignore-native','owner_withdrawn=native_idle&&','owner_withdrawn=',['--lifetime','1']),
 ('ignore-independent-owner','owner_withdrawn=native_idle&&!owner_enabled&&','owner_withdrawn=native_idle&&',['--lifetime','1']),
 ('ignore-pending','owner_withdrawn=native_idle&&!owner_enabled&&!owner_request&&(owner_pending==0)','owner_withdrawn=native_idle&&!owner_enabled',['--lifetime','1']),
 ('write-not-fault','end else fault(MALFORMED);\n             end','end else if(avs_address!=19)fault(MALFORMED);\n             end',['--lifetime','1'])]
 with tempfile.TemporaryDirectory() as td:
  for name,old,new,flags in cases:
   assert src.count(old)==1,(name,src.count(old))
   path=Path(td)/(name+'.sv');path.write_text(src.replace(old,new,1))
   r=subprocess.run(script+flags+['--supervisor',str(path)],capture_output=True,text=True,timeout=30)
   assert r.returncode and 'FATAL:' in r.stdout,(name,r.stdout,r.stderr)
   print('REJECT',name)
 print(f'PASS {len(cases)} compiled AFSM v3 lifetime defects rejected')
if __name__=='__main__':main()

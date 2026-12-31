"""Compiling AFSM v2 C faults checked against real document AFSM RTL."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--font',required=True,type=Path);a=p.parse_args()
 src=(ROOT/'Software/tools/atlas_file_admin_client.c').read_text()
 cases=[
 ('version','ver!=profile||','',False),
 ('reserved-status','&&!(a->document_status&~DOCUMENT_KNOWN)','',False),
 ('start-manager-drain','    if(!doc_drained(a))return SUP_DENIED;','',False),
 ('stop-drain','&&(!drain||doc_drained(a))','&&((void)drain,true)',False),
 ('owner-drain','if(!doc_drained(a)||!doc_code_clear(a))return SUP_DENIED;','if(!doc_code_clear(a))return SUP_DENIED;',True),
 ('owner-code','if(!doc_drained(a)||!doc_code_clear(a))return SUP_DENIED;','if(!doc_drained(a))return SUP_DENIED;',True),
 ('observe-code','!=required||!doc_code_clear(a))return SUP_DENIED;', '!=required)return SUP_DENIED;',True)]
 script=['python','-u',str(ROOT/'Tools/test_atlas_document_admin_client.py'),'--iverilog-root',str(a.iverilog_root.resolve())]
 with tempfile.TemporaryDirectory() as td:
  for name,before,after,full in cases:
   assert src.count(before)==1,(name,src.count(before))
   m=Path(td)/(name+'.c');m.write_text(src.replace(before,after,1))
   r=subprocess.run(script+(['--font',str(a.font.resolve())] if full else []),env=dict(os.environ,ATLAS_ADMIN_CLIENT_SOURCE=str(m)),capture_output=True,text=True,timeout=240)
   assert r.returncode and 'AssertionError' in r.stderr and 'error:' not in r.stderr,(name,r.stdout[-2000:],r.stderr[-2000:])
   print('REJECT',name,flush=True)
 print(f'PASS {len(cases)} compiled AFSM v2 C mutations rejected')
if __name__=='__main__':main()

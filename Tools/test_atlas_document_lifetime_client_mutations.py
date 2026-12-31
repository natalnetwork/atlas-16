"""Compiled v3 client faults on actual typed RTL. No physical access."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--font',required=True,type=Path);a=p.parse_args()
 src=(ROOT/'Software/tools/atlas_file_admin_client.c').read_text()
 cases=[
 ('version','ver!=profile||','',False),
 ('reserved-lifetime','||(a->lifetime_status&~LIFETIME_KNOWN)','',False),
 ('nonce-composition','(a->lifetime_status&NONCES_FRESH)!=NONCES_FRESH||','',False),
 ('freshness-reappears','||a->seen_nonfresh','',False),
 ('lost-lifetime-read','if(!rd(a,LIFETIME_STATUS,&a->lifetime_status)||(a->lifetime_status&~LIFETIME_KNOWN))','if((rd(a,LIFETIME_STATUS,&a->lifetime_status),0)||(a->lifetime_status&~LIFETIME_KNOWN))',False),
 ('open-fresh','a->lifetime_status!=LIFETIME_KNOWN||','',False),
 ('open-drains','!doc_drained(a)||(s&DRAINS)!=DRAINS','!doc_drained(a)',False),
 ('withdrawal','(a->profile!=3||(a->lifetime_status&ATLAS_ADMIN_OWNER_WITHDRAWN))',"1",False),
 ('torn-lifetime','||l!=a->lifetime_status','',False),
 ('false-withdrawal','if((l&ATLAS_ADMIN_OWNER_WITHDRAWN)&&','if(0&&(l&ATLAS_ADMIN_OWNER_WITHDRAWN)&&',False),
 ('observe-owner','if(a->profile==3&&(a->lifetime_status&(ATLAS_ADMIN_RESET_FRESH|ATLAS_ADMIN_OWNER_WITHDRAWN)))return SUP_DENIED;','',True)]
 script=['python','-u',str(ROOT/'Tools/test_atlas_document_lifetime_client.py'),'--iverilog-root',str(a.iverilog_root.resolve())]
 managed=['python','-u',str(ROOT/'Tools/test_atlas_document_admin_client.py'),'--iverilog-root',str(a.iverilog_root.resolve()),'--font',str(a.font.resolve()),'--lifetime']
 with tempfile.TemporaryDirectory() as td:
  for name,before,after,full in cases:
   assert src.count(before)==1,(name,src.count(before))
   m=Path(td)/(name+'.c');m.write_text(src.replace(before,after,1))
   r=subprocess.run(managed if full else script,env=dict(os.environ,ATLAS_ADMIN_CLIENT_SOURCE=str(m)),capture_output=True,text=True,timeout=240)
   assert r.returncode and 'AssertionError' in r.stderr and 'error:' not in r.stderr,(name,r.stdout[-2000:],r.stderr[-2000:])
   print('REJECT',name,flush=True)
 print(f'PASS {len(cases)} compiled AFSM v3 client defects rejected')
if __name__=='__main__':main()

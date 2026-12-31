"""Compile independent external-owner lifetime defects and reject behavior.
Two actual independent RTL simulations and only private disposable images.
"""
import argparse,concurrent.futures,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--font',required=True,type=Path);a=p.parse_args()
 bridge=ROOT/'Software/tools/atlas_file_admin_lifetime_bridge.c';service=ROOT/'Software/tools/atlas_file_hps_service.c'
 cases=[
  ('silent-platform-loss',bridge,'ATLAS_ADMIN_BRIDGE_SOURCE','(b->receipt_seen&&!same(&b->receipt,&a))','(b->receipt_seen&&0)','epoch-loss'),
  ('omitted-external-stop',bridge,'ATLAS_ADMIN_BRIDGE_SOURCE','if(atlas_file_admin_stop_owner(b->admin)!=SUP_OK)return lose(b);','return 0;','normal'),
  ('bypass-external-finish-gate',service,'ATLAS_HPS_SERVICE_SOURCE','if(!s->board_withdraw)return adw_joint_drain(s);','if(s->board_withdraw)return 1;\n    if(!s->board_withdraw)return adw_joint_drain(s);','normal'),
 ]
 with tempfile.TemporaryDirectory() as td:
  def run(case):
   name,source,var,old,new,mode=case;s=source.read_text();assert s.count(old)==1,name
   f=Path(td)/(name+'.c');f.write_text(s.replace(old,new,1))
   cmd=['python','-u',str(ROOT/'Tools/test_atlas_native_document_managed_live_rtl.py'),'--font',str(a.font.resolve()),'--iverilog-root',str(a.iverilog_root.resolve()),'--bridge','--case',mode]
   r=subprocess.run(cmd,env=dict(os.environ,**{var:str(f)}),capture_output=True,text=True,timeout=240)
   assert r.returncode and 'BOUND '+mode in r.stdout and 'AssertionError' in r.stderr and 'error:' not in r.stderr,(name,r.stdout[-1800:],r.stderr[-1800:])
   return name
  with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
   for name in pool.map(run,cases):print('REJECT',name,flush=True)
 print('PASS 3 compiled external lifetime bridge defects rejected')
if __name__=='__main__':main()

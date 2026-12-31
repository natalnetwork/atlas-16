"""Actual independent service freshness; no physical reset generation claimed."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 src=hw/'atlas_native_doc_hps_service.sv';top='tb_atlas_document_reset_fresh'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  def run(s,good):
   exe=d/'test';subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,'-y',str(hw),'-Y','.sv','-o',str(exe),str(s),str(hw/'atlas_file_guest_mmio.sv'),str(hw/(top+'.sv'))],check=True,capture_output=True)
   r=subprocess.run([str(iv/'bin/vvp'),'-M',str(libs),str(exe)],capture_output=True,text=True,timeout=10)
   assert r.returncode==0 and 'PASS' in r.stdout if good else r.returncode!=0 and 'FAIL' in r.stdout,(r.stdout,r.stderr)
   if good:print(r.stdout.strip())
  run(src,True)
  cases=[('if(trusted_owner_enabled)owner_seen<=1;','if(trusted_owner_enabled)owner_seen<=0;'),
         ('&&!owner_seen&&!trusted_owner_enabled','&&!trusted_owner_enabled'),
         ('&&!owner_seen&&!trusted_owner_enabled','&&!owner_seen'),
         ('&&adw_c_nonce_fresh_host',''),
         # CPU reset must not clear boot-lifetime freshness.
         ('if(reset)begin c_drain_sync','if(reset||cpu_rst)begin c_drain_sync')]
  text=src.read_text()
  for i,(before,after) in enumerate(cases):
   assert text.count(before)==1
   s=d/f'mut{i}.sv';s.write_text(text.replace(before,after,1));run(s,False);print('REJECT service freshness mutation',i)
  print(f'PASS {len(cases)} compiled service freshness mutations rejected')
if __name__=='__main__':main()

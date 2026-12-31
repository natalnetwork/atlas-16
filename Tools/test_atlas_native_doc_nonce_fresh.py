"""Actual ADW1 nonce-zero/reset freshness, not a durable reset generation."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 cdc=hw/'atlas_native_doc_witness_cdc.sv';window=hw/'atlas_native_doc_witness_window.sv'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  def run(top,h,c,src=cdc,win=window,ok=True):
   exe=d/'test';subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,f'-P{top}.H_HALF={h}',f'-P{top}.C_HALF={c}','-o',str(exe),str(hw/'atlas_ne2000_cdc_mailbox.sv'),str(src),str(win),str(hw/(top+'.sv'))],check=True)
   r=subprocess.run([str(iv/'bin/vvp'),'-M',str(libs),str(exe)],capture_output=True,text=True,timeout=10)
   assert (r.returncode==0 and 'PASS' in r.stdout) if ok else (r.returncode!=0 and 'FAIL' in r.stdout),(r.stdout,r.stderr)
   if ok:print(r.stdout.strip())
  for top in ('tb_atlas_native_doc_witness_cdc','tb_atlas_native_doc_witness_window'):
   for h,c in [(7,5),(3,11),(13,2),(5,5),(2,19),(17,3)]:run(top,h,c)
  cases=[('cdc','h_virgin<=0;','h_virgin<=1;'),('cdc','c_virgin<=0;','c_virgin<=1;'),
         ('cdc','h_nonce_fresh=h_drained&&h_rearmed&&h_virgin&&h_last_nonce==0','h_nonce_fresh=h_drained&&h_rearmed&&h_last_nonce==0'),
         ('cdc','c_nonce_fresh=c_drained&&c_virgin&&c_last_nonce==0','c_nonce_fresh=c_drained&&c_last_nonce==0'),
         ('window','&&qnonce==0&&!fault','&&qnonce==0'),
         ('window','h_nonce_fresh=h_drained&&cdc_h_fresh&&qnonce==0&&!fault','h_nonce_fresh=h_drained')]
  for i,(kind,old,new) in enumerate(cases):
   src=cdc if kind=='cdc' else window;text=src.read_text();assert text.count(old)==1
   m=d/f'mut{i}.sv';m.write_text(text.replace(old,new,1))
   run('tb_atlas_native_doc_witness_'+kind,7,5,src=m if kind=='cdc' else cdc,win=m if kind=='window' else window,ok=False)
   print('REJECT nonce freshness mutation',i)
  print(f'PASS {len(cases)} compiled freshness mutations rejected')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Actual patched R6-system-top address/operand proof, test-only forced state."""
import argparse,io,subprocess,tempfile,zipfile
from pathlib import Path
from prepare_file_document_sector_store import patch_top,patch_cpu
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('r6',type=Path);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');a=p.parse_args()
 hw=ROOT/'Hardware'
 with zipfile.ZipFile(a.r6) as z:
  m=[n for n in z.namelist() if n.endswith('/source-map-r6.zip')];assert len(m)==1
  with zipfile.ZipFile(io.BytesIO(z.read(m[0]))) as src:
   def get(name):
    keys=[n for n in src.namelist() if n.endswith('/rtl/'+name)];assert len(keys)==1
    return src.read(keys[0]).decode()
   cpu=patch_cpu(get('hack_cpu.sv'));top=patch_top(get('atlas16_top.sv'))
 assert cpu==(hw/'hack_cpu.sv').read_text()
 old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert cpu.count(old)==1
 cpu=cpu.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),')
 iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'hack_cpu.sv').write_text(cpu);(d/'atlas16_top.sv').write_text(top);exe=d/'test.vvp'
  name='tb_atlas_sector_store_top_decode';r=subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',name,'-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'-Y','.sv','-o',str(exe),str(hw/(name+'.sv')),str(d/'atlas16_top.sv'),str(hw/'atlas_file_guest_mmio.sv'),str(d/'hack_cpu.sv')],capture_output=True,text=True)
  if r.returncode:raise RuntimeError(r.stderr[-10000:])
  r=subprocess.run([str(iv/'bin/vvp'),'-M',str(libs),str(exe)],capture_output=True,text=True,timeout=60,cwd=hw/'experimental')
  assert r.returncode==0,r.stdout+r.stderr;print(r.stdout.strip())
if __name__=='__main__':main()

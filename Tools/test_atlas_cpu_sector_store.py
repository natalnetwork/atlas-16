#!/usr/bin/env python3
"""Actual paired CPU and sector RTL; Icarus pure-store packed struct alias."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--mutations',action='store_true');a=p.parse_args()
 hw=ROOT/'Hardware';raw=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),'
 assert raw.count(old)==1
 raw=raw.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),')
 variants=[('baseline',raw)]
 if a.mutations:
  for name,old,new in [('wrong-y','? sector_mem_in : reg_a','? mem_in : reg_a'),
                       ('ignore-a','? sector_mem_in : reg_a','? reg_a : reg_a'),
                       ('always-m','? sector_mem_in : reg_a','? sector_mem_in : sector_mem_in')]:
   assert raw.count(old)==1,old;variants.append((name,raw.replace(old,new,1)))
 iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl'
 for name,source in variants:
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);cpu=d/'hack_cpu.sv';cpu.write_text(source)
   exe=d/'test.vvp';r=subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s','tb_atlas_cpu_sector_store','-o',str(exe),str(cpu),str(hw/'atlas_sector_transport.sv'),str(hw/'atlas_sector_mmio.sv'),str(hw/'tb_atlas_cpu_sector_store.sv')],capture_output=True,text=True)
   if r.returncode:raise RuntimeError(r.stderr[-10000:])
   r=subprocess.run([str(iv/'bin/vvp'),'-M',str(libs),str(exe)],capture_output=True,text=True,timeout=60)
   if name=='baseline':assert r.returncode==0,r.stdout+r.stderr;print(r.stdout.strip())
   else:
    assert r.returncode!=0 and ('sector operand difference' in r.stdout+r.stderr or 'unrelated read path' in r.stdout+r.stderr),(name,r.stdout,r.stderr)
    print('rejected executable mutation',name)
if __name__=='__main__':main()

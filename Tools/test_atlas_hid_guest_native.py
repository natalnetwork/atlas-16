#!/usr/bin/env python3
"""Actual native 45 MHz/720p Atlas core+typed HID; short guest fixture only."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--classic-candidate',action='store_true');a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 top='tb_atlas_hid_guest_native'
 with tempfile.TemporaryDirectory() as td:
  exe=Path(td)/'sim';alias=Path(td)/'hack_cpu.sv';cpu=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert cpu.count(old)==1;alias.write_text(cpu.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'));font=hw/'experimental/atlas_native12x21.hex'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',top,f'-P{top}.FONT_FILE="{font}"',f'-P{top}.CLASSIC_CANDIDATE={int(a.classic_candidate)}','-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'-Y','.sv','-o',str(exe),str(hw/(top+'.sv')),str(hw/'atlas16_top.sv'),str(hw/'atlas_file_guest_mmio.sv'),str(alias)],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe)],check=True,timeout=60)
if __name__=='__main__':main()

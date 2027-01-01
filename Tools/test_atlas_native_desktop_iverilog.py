#!/usr/bin/env python3
"""Four-state test of the separate extended GUI prototype; no authority pin change."""
import argparse,subprocess
from pathlib import Path
from test_atlas_native_desktop_verilator import DIRECT_CASES,run,ROOT

def compile_fixture(iv,out,case):
 hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';top='tb_atlas_hid_pinned_boot';exe=out/'sim';alias=out/'hack_cpu.sv'
 # Preserve the already independently qualified Icarus alias workaround:
 # expose the packed-structure member as an equivalent named local wire.
 cpu=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert cpu.count(old)==1
 alias.write_text(cpu.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
 cli=DIRECT_CASES[case][0] if case in DIRECT_CASES else 5
 cmd=[str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,f'-P{top}.DDR=1',f'-P{top}.CLI={cli}',f'-P{top}.TRACE_HISTORY=0',f'-P{top}.FONT_FILE="{hw}/experimental/atlas_native12x21.hex"','-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'-Y','.sv','-o',str(exe),str(hw/(top+'.sv')),str(hw/'tb_ddr_peer_sparse_model.sv'),str(hw/'atlas16_top.sv'),str(hw/'atlas_file_guest_mmio.sv'),str(alias)]
 with (out/'build.log').open('x') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
 return exe

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--case',choices=('terminal',*DIRECT_CASES),required=True);a=p.parse_args()
 out=a.output.resolve();assert not out.exists() and not out.is_symlink();out.mkdir();iv=a.iverilog_root.resolve()
 run(compile_fixture(iv,out,a.case),out,a.case,'X',iverilog=iv)
if __name__=='__main__':main()

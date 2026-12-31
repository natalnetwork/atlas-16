"""Actual top CPU -> local RAM guard test using explicit synthetic ROM.
Icarus temporary equivalent pure-store port alias, no physical board.
"""
import argparse,subprocess,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
from hackasm import first_pass,second_pass
def fixture():
 words=[0]*90112
 def setwords(entries):return ''.join(f'@{v}\nD=A\n@{a}\nM=D\n' for a,v in entries)
 s=setwords([(3521,2),(3254,1),(3527,7),(3610,7),(3611,7),(3529,1),(2805,1),(9926,0),
 (14752,4369),(100,4369),(120,5000)])
 pc=len(s.splitlines());s+=f'@120\nMD=M-1\n@{pc}\nD;JGT\n'
 s+=setwords([(3526,10),(14752,8738)])+'@14752\nD=M\n@101\nM=D\n'+setwords([(3526,0)])
 pc=len(s.splitlines());s+=f'@{pc}\n0;JMP\n'
 lines=s.splitlines();code=[int(w,2) for w in second_pass(lines,first_pass(lines))];words[:len(code)]=code
 return words
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--top-source',type=Path,default=ROOT/'Hardware/atlas16_top.sv');a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';top='tb_atlas_document_code_top'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=d/'fixture';rom.write_text(''.join(f'{w:04x}\n' for w in fixture()))
  old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';raw=(hw/'hack_cpu.sv').read_text();assert raw.count(old)==1
  alias=d/'hack_cpu.sv';alias.write_text(raw.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  exe=d/'rtl';subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',top,'-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'-Y','.sv','-o',str(exe),str(hw/(top+'.sv')),str(a.top_source.resolve()),str(hw/'atlas_file_guest_mmio.sv'),str(alias)],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe),f'+fixture={rom}'],check=True,timeout=180)
if __name__=='__main__':main()

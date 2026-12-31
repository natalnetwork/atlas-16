"""Actual top, opt-in ADW routing while CPU held/untrusted. No board.

Icarus 11 has an elaboration assertion on direct packed-struct member
c.comp in the pre-existing pure-store generate port. Icarus-only test
uses a temporary equivalent 6-bit wire alias; production CPU source is
unchanged. Verilator can compile the original source directly.
"""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--verilator',type=Path);g.add_argument('--iverilog-root',type=Path);p.add_argument('--top-source',type=Path,default=ROOT/'Hardware/atlas16_top.sv');a=p.parse_args();hw=ROOT/'Hardware';top='tb_atlas_document_top_candidate'
 with tempfile.TemporaryDirectory() as td:
  work=Path(td)
  if a.iverilog_root:
   src=(hw/'hack_cpu.sv').read_text()
   old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),'
   assert src.count(old)==1
   alias=work/'hack_cpu_icarus.sv';alias.write_text(src.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
   iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl'
  for en,doc,bad,access in ((1,1,0,1),(1,0,0,1),(0,1,0,1),(1,1,1,1),(0,0,0,1),(1,2,0,1),(1,1,0,0)):
   obj=work/f'obj-{en}-{doc}-{bad}-{access}'
   if a.verilator:
    subprocess.run([str(a.verilator.resolve()),'--binary','--timing','-Wno-fatal','--top-module',top,
    f'-GENABLE={en}',f'-GDOCUMENT={doc}',f'-GBAD={bad}',f'-GADW_ACCESS={access}','--Mdir',str(obj),'-j','4','-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),
    str(hw/(top+'.sv')),str(a.top_source.resolve()),str(hw/'atlas_file_guest_mmio.sv')],check=True,timeout=300)
    cmd=[str(obj/('V'+top))]
   else:
    subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',top,'-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'-Y','.sv',
      f'-P{top}.ENABLE={en}',f'-P{top}.DOCUMENT={doc}',f'-P{top}.BAD={bad}',f'-P{top}.ADW_ACCESS={access}','-o',str(obj),
      str(hw/(top+'.sv')),str(a.top_source.resolve()),str(hw/'atlas_file_guest_mmio.sv'),str(alias)],check=True,timeout=60)
    cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(obj)]
   subprocess.run(cmd,check=True,timeout=45)
 print('PASS 7 actual top relative document profile cases; '+('Icarus temporary equivalent CPU port alias' if a.iverilog_root else 'exact Verilator source'))
if __name__=='__main__':main()

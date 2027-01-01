#!/usr/bin/env python3
"""Actual archived candidate elaboration with OLD Qsys port declarations; no vendor generation."""
import argparse,json,re,subprocess,tarfile,tempfile
from pathlib import Path
from prepare_atlas_document45_hid import generate,kit_rows,core,shell,TOP,sha,ROOT
from test_hps_ddr_board import declarations
from atlas_45mhz_profile import physical_hid_rom,HID_BOOT_PIN
QPIN='fe4f86815e0c23a3817a21542c1407f33cae40134847304b6020ccf2b097e337';MODULE='atlas_file_document_hps'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('kit',type=Path);p.add_argument('prior_qsys_evidence',type=Path);a=p.parse_args();assert sha(a.prior_qsys_evidence.read_bytes())==QPIN
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);out=d/'candidate';generate(a.kit,out);rtl=out/'rtl';rows=kit_rows(a.kit)
  for n,b in rows.items():
   if n.startswith(('source/','pll/')):assert (out/n).read_bytes()==b
   if n.startswith('candidate/') and n not in ('candidate/rtl/atlas16_top.sv','candidate/rtl/atlas_file_supervisor_mmio.sv','candidate/rtl/atlas_file_board_services.sv','candidate/instruction_store_45mhz.rom16le','candidate/rtl/'+TOP,'candidate/source-profile.json'):assert (out/n[len('candidate/'):]).read_bytes()==b,n
  assert (rtl/'atlas16_top.sv').read_bytes()==core(rows['candidate/rtl/atlas16_top.sv'].decode()).encode()
  assert (rtl/TOP).read_bytes()==shell(rows['candidate/rtl/'+TOP].decode()).encode()
  assert (out/'instruction_store_45mhz.rom16le').read_bytes()==physical_hid_rom(rows['candidate/instruction_store_45mhz.rom16le'])
  assert sha((out/'instruction_store_45mhz.rom16le').read_bytes())==HID_BOOT_PIN
  assert (rtl/'atlas_file_board_services.sv').read_bytes()==(ROOT/'Hardware/atlas_file_board_services.sv').read_bytes()
  meta=json.loads((out/'source-profile.json').read_text());assert meta['rom_sha256']==HID_BOOT_PIN and meta['admin_profile']==5 and not meta['physical_access_allowed'] and not meta['full_hps_boot_qualified']
  with tarfile.open(a.prior_qsys_evidence,'r:gz') as t:
   names={m.name.lstrip('./'):m for m in t if m.isfile()};v=t.extractfile(names[MODULE+'/synthesis/'+MODULE+'.v']).read().decode();ports=declarations(v,MODULE)
   (d/'cdc.sv').write_bytes(t.extractfile(names[MODULE+'/synthesis/submodules/atlas_ne2000_cdc_mailbox.sv']).read())
  stub=d/'ports_only.v';stub.write_text('module '+MODULE+'(\n'+',\n'.join(f'{di} wire '+(f'[{w-1}:0] ' if w>1 else '')+n for n,(di,w) in ports.items())+'\n); endmodule\n'+'\n'.join('module '+n+'(input wire refclk,rst,output wire outclk_0,locked); endmodule' for n in ('atlas_system_pll','atlas_text_pixel_pll')))
  cpu=(rtl/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert cpu.count(old)==1
  alias=d/'hack_cpu.sv';alias.write_text(cpu.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  iv=ROOT.parent/'toolchain/iverilog/usr';lib=iv/'lib/x86_64-linux-gnu/ivl';run=subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(rtl),'-DATLAS_BEHAVIORAL_XSD_PHY','-s',TOP[:-3],'-o',str(d/'ports_only.vvp'),str(stub),str(d/'cdc.sv'),*map(str,sorted(p for p in rtl.glob('*.sv') if p.name!='hack_cpu.sv')),str(alias)],text=True,capture_output=True,timeout=120)
  assert run.returncode==0 and not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',run.stderr),run.stderr
  print('PASS 45/HID shell source delta and exact',len(ports),'OLD Qsys port declarations; neither generated nor fit')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Elaborate exact patched R8 sources with OLD Qsys port declarations only.
This verifies structural wiring, not generated 45 MHz Qsys, PLL or timing.
"""
import argparse,io,json,re,subprocess,tarfile,tempfile,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_atlas_document_clock45 import generate,extract_r8,patch_core,patch_shell,patch_sound,patch_services,NEW_PIN,sha,ROOT
from test_hps_ddr_board import declarations
QPIN='fe4f86815e0c23a3817a21542c1407f33cae40134847304b6020ccf2b097e337'
MODULE='atlas_file_document_hps';TOP='atlas_file_document_continuity_board_top'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('r8',type=Path);p.add_argument('prior_qsys_evidence',type=Path);a=p.parse_args();assert sha(a.prior_qsys_evidence.read_bytes())==QPIN
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);out=d/'candidate';generate(a.r8,out);rtl=out/'rtl';base=extract_r8(a.r8);profile=json.loads((out/'source-profile.json').read_text());assert not profile['physical_access_allowed'] and not profile['qsys_generated_verified'] and not profile['pll_generated_verified'] and not profile['board_fit_verified']
  patchers={'atlas16_top.sv':patch_core,'sound_chip.sv':patch_sound,'atlas_file_board_services.sv':patch_services,TOP+'.sv':patch_shell}
  for n,b in base.items():
   if not n.startswith('rtl/'):continue
   old=b;new=(out/n).read_bytes();name=Path(n).name
   if name in patchers:assert new==patchers[name](old.decode()).encode() and new!=old
   else:assert new==old,n
  shell=(rtl/(TOP+'.sv')).read_text();assert shell.count('.refclk(CLOCK_50)')==4 and '.clk_clk(system_clk)' in shell and '.overlay_device_clk_clk(system_clk)' in shell and '.FILE_H_CLK(system_clk)' in shell and '.CLOCK_50(system_clk)' in shell
  assert not re.search(r'\.clk\(CLOCK_50\)|\.sys_clk\(CLOCK_50\)',shell) and '.SYSTEM_CLOCK_HZ(45_000_000)' in shell and '.HEARTBEAT_TICKS(225000000)' in shell
  assert '\ncreate_clock -name board_ref -period 20.000' in (out/'atlas_document_v4_45.sdc').read_text() and 'derive_pll_clocks' in (out/'atlas_document_v4_45.sdc').read_text() and 'set_clock_groups' not in (out/'atlas_document_v4_45.sdc').read_text()
  qmeta=json.loads((out/'qsys_source'/(MODULE+'_source.json')).read_text());assert qmeta['source_sha256']==profile['qsys_sha256'] and qmeta['source_clock_hz']==45000000
  assert sha((out/'instruction_store_45mhz.rom16le').read_bytes())==NEW_PIN
  with tarfile.open(a.prior_qsys_evidence,'r:gz') as t:
   names={m.name.lstrip('./'):m for m in t if m.isfile()}
   # Extract exactly two verified prior files, do not execute archive scripts.
   f=names[MODULE+'/synthesis/'+MODULE+'.v'];v=t.extractfile(f).read().decode();ports=declarations(v,MODULE)
   f=names[MODULE+'/synthesis/submodules/atlas_ne2000_cdc_mailbox.sv'];(d/'cdc.sv').write_bytes(t.extractfile(f).read())
  stub=d/'ports_only.v';stub.write_text('module '+MODULE+'(\n'+',\n'.join(f'{di} wire '+(f'[{w-1}:0] ' if w>1 else '')+n for n,(di,w) in ports.items())+'\n); endmodule\n'+'\n'.join('module '+n+'(input wire refclk,rst,output wire outclk_0,locked); endmodule' for n in ('atlas_system_pll','atlas_text_pixel_pll')))
  cpu=(rtl/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert cpu.count(old)==1
  alias=d/'hack_cpu.sv';alias.write_text(cpu.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  iv=ROOT.parent/'toolchain/iverilog/usr';lib=iv/'lib/x86_64-linux-gnu/ivl';run=subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(rtl),'-DATLAS_BEHAVIORAL_XSD_PHY','-s',TOP,'-o',str(d/'ports_only.vvp'),str(stub),str(d/'cdc.sv'),*map(str,sorted(p for p in rtl.glob('*.sv') if p.name!='hack_cpu.sv')),str(alias)],text=True,capture_output=True,timeout=120)
  assert run.returncode==0 and not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',run.stderr),run.stderr
  print('PASS 45 MHz shell elaboration against',len(ports),'OLD Qsys port declarations, real source dependencies; no generated-clock or Qsys behavior claimed')
if __name__=='__main__':main()

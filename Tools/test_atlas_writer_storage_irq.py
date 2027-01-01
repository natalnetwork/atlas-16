#!/usr/bin/env python3
"""Actual IRQ/controller and synthetic storage, no physical bank assignment."""
import argparse,struct,subprocess,sys,tempfile
from pathlib import Path
from hackasm import first_pass
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from test_atlas_protected_direct_launch import FONT
from test_atlas_writer_receipt_store import valid_case
ROOT=Path(__file__).resolve().parents[1]
def run(iv):
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);a=d/'storage.asm';services=(ROOT/'Software/os/services.asm').read_text();timer=services[services.index('(TIMER_ISR)'):]
  font=(ROOT/'Software/os/graphics_writer_font_capture.asm').read_text()
  receipt=(ROOT/'Software/os/graphics_writer_receipt_store.asm').read_text()
  # Enable only the experimental timer-only variant, once it exists.
  from atlas_writer_storage_irq import allow_timer
  font=allow_timer(font,"WFC_CLEAR","WFC_IRQ_OK");receipt=allow_timer(receipt,"WRC_RETURN","WRC_IRQ_OK")
  start='@12139\nD=M\n@WR_FONT_CAPTURE\nD;JEQ\nD=D-1\n@WR_FONT_COMPARE\nD;JEQ\n@WR_CAPTURE_STORE\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'
  a.write_text(start+font+'\n'+receipt+'\n'+timer);labels=first_pass(a.read_text().splitlines());o=d/'storage.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True);rom=[int(x,2) for x in o.read_text().splitlines()]
  f=import_font(FONT,size=14,codepoints=range(32,127));words=struct.unpack('<2003H',encode_font(f));q=valid_case(1,55,123)
  for fn,vals in [('storage.hex',rom),('font.hex',words),('receipt.hex',q['record'])]:
   (d/fn).write_text(''.join(f'{v:04x}\n' for v in vals))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_storage_irq',f'-Ptb_atlas_writer_storage_irq.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_storage_irq.TIMER_PC={labels["TIMER_ISR"]}',f'-Ptb_atlas_writer_storage_irq.DONE_PC={labels["DONE"]}','-o',str(exe),str(alias),str(hw/'atlas_cpu_bank.sv'),str(hw/'atlas_bank_window.sv'),str(hw/'atlas_irq_controller.sv'),str(hw/'tb_atlas_writer_storage_irq.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');run(p.parse_args().iverilog_root.resolve())

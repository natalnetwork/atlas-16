#!/usr/bin/env python3
"""Actual native TIMER_ISR during protected bank reads, real CPU/IRQ/window RTL."""
import argparse,subprocess,sys,tempfile
from pathlib import Path
from hackasm import first_pass
from atlas_writer_frame_capture import source,frame_words
ROOT=Path(__file__).resolve().parents[1]
def run(iv):
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);a=d/'irq.asm';services=(ROOT/'Software/os/services.asm').read_text();timer=services[services.index('(TIMER_ISR)'):]
  a.write_text('@WR_FRAME_EXTRACT\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+source()+timer);labels=first_pass(a.read_text().splitlines());o=d/'irq.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True);rom=[int(x,2) for x in o.read_text().splitlines()]
  txt=''.join(chr(32+(j*17)%95) for j in range(55))
  (d/'irq_extract.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'frame.hex').write_text(''.join(f'{v:04x}\n' for v in frame_words(txt)[:400]));(d/'text.hex').write_text(''.join(f'{v:04x}\n' for v in [*map(ord,txt),0]))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_frame_irq',f'-Ptb_atlas_writer_frame_irq.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_frame_irq.TIMER_PC={labels["TIMER_ISR"]}','-o',str(exe),str(alias),str(hw/'atlas_cpu_bank.sv'),str(hw/'atlas_bank_window.sv'),str(hw/'atlas_irq_controller.sv'),str(hw/'tb_atlas_writer_frame_irq.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');run(p.parse_args().iverilog_root.resolve())

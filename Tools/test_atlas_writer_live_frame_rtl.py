#!/usr/bin/env python3
"""Actual linked eight-page ROM, actual overlay+CPU+IRQ+bank gate integration."""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_protected_direct_launch import FONT,FLAGS,profile_source,build_rom
from atlas_native_writer_identity import expected_image
from atlas_writer_frame_capture import frame_words
from test_atlas_writer_render_frame import CANDIDATE_SHA
ROOT=Path(__file__).resolve().parents[1]
def run(iv):
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True)
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags)
 assert hashlib.sha256(raw).hexdigest()==CANDIDATE_SHA
 rom=struct.unpack('<90112H',raw);writer=struct.unpack('<1480H',expected_image())
 frames=[frame_words('AT')[:400] for _ in range(7)];frames[2][260]^=1;frames[4]=frame_words('A\n')[:400]
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for name,words in (('live_rom',rom),('writer',writer),('frames',[v for frame in frames for v in frame])):(d/(name+'.hex')).write_text(''.join(f'{v:04x}\n' for v in words))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  tb='tb_atlas_writer_live_frame_gate'
  params={k:l[v][1] for k,v in (('GUI_PC','SHELL_APP_GUI_OK'),('SKIP_PC','WR_RENDER_ID_SKIP'),('RESUME_PC','WR_RENDER_ID_RESUME'),('OBSERVE_PC','WR_RENDER_FRAME_OBSERVED'),('SCRUB_PC','WR_RENDER_FRAME_SCRUBBED'),('TIMER_PC','TIMER_ISR'))}
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s',tb,*[f'-P{tb}.{k}={v}' for k,v in params.items()],'-o',str(exe),str(alias),*[str(hw/x) for x in ('atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_irq_controller.sv',tb+'.sv')]],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');run(p.parse_args().iverilog_root.resolve())

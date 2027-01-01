#!/usr/bin/env python3
"""Actual current image/font/pair PRE gate in eight-page synchronous RTL."""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_protected_direct_launch import FONT,FLAGS,profile_source,build_rom
from atlas_native_writer_identity import expected_image
from atlas_writer_marker_state import Marker
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
ROOT=Path(__file__).resolve().parents[1]
PIN='425b664833cd3ebb0f8748d813cbfce4da73ae315ea77ddffc59343d386adfe4'
def run(iv):
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True,writer_marker_code_candidate=True,writer_marker_live_candidate=True,writer_storage_trial_candidate=True,writer_storage_commit_trial_candidate=True,writer_pair_live_trial_candidate=True,writer_predraw_fullproof_trial_candidate=True)
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags);assert hashlib.sha256(raw).hexdigest()==PIN
 rom=struct.unpack('<90112H',raw);writer=struct.unpack('<1480H',expected_image());f=import_font(FONT,size=14,codepoints=range(32,127));font=struct.unpack('<2003H',encode_font(f))
 before=Marker(8,0x10008,0,2,(1,2),1)
 records=[]
 for t in (0,1):
  text=[65] if t==0 else [65,84]
  records.extend([21079,t,8,8,1,t+1,0,len(text),*text,*[0]*(56-len(text))])
 expected=[]
 for case in range(5):
  m=before
  if case==2:m=m.rebind(8,0x10008,0,1,trusted=True,drained=True)
  if case not in (3,4):m=m.prepare(8,0x10008,0,1,0,trusted=True,drained=True)
  expected.extend(m.pack())
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for name,words in (('live_rom',rom),('marker',before.pack()),('pair',records),('expected',expected),('font',font),('writer',writer)):(d/(name+'.hex')).write_text(''.join(f'{v:04x}\n' for v in words))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  tb='tb_atlas_writer_predraw_fullproof_gate'
  params={k:l[v][1] for k,v in (('GUI_PC','SHELL_APP_GUI_DRAW'),('SKIP_PC','WR_MARKER_PRE_RESUME'),('FIX_PC','WR_PAIR_QUERY_FIXTURE'),('OBSERVE_PC','WR_PAIR_QUERY_OBSERVED'),('SCRUB_PC','WR_PAIR_QUERY_SCRUBBED'),('TIMER_PC','TIMER_ISR'),('ID_PC','WR_PAIR_ID_OBSERVED'),('FONT_PC','WR_PAIR_FONT_OBSERVED'),('STOP_PC','WRITER_GATE_STOP'))}
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s',tb,*[f'-P{tb}.{k}={v}' for k,v in params.items()],'-o',str(exe),str(alias),*[str(hw/x) for x in ('atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_irq_controller.sv',tb+'.sv')]],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');run(p.parse_args().iverilog_root.resolve())

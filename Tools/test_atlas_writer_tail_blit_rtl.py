#!/usr/bin/env python3
"""Actual eight-overlay tail gate using real CPU/IRQ/bank window/blitter RTL.

Synthetic initialized prior frames and receipts; compare all 204960
back-surface words before present. No physical acquisition or trust grant.
"""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_protected_direct_launch import FONT,FLAGS,profile_source,build_rom
from atlas_native_writer_identity import expected_image
from atlas_writer_marker_state import Marker
from atlas_writer_frame_capture import frame_words
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from atlas_app import AppMachine,GUI
from test_atx3_gui_render import raster
ROOT=Path(__file__).resolve().parents[1]
PIN='e140341e943bbd49e6b1f1a963d01f6385a9eddff5d09053d55da43827eb3a5d'
def run(iv):
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True,writer_marker_code_candidate=True,writer_marker_live_candidate=True,writer_storage_trial_candidate=True,writer_storage_commit_trial_candidate=True,writer_pair_live_trial_candidate=True,writer_predraw_fullproof_trial_candidate=True,writer_tail_blit_trial_candidate=True,writer_tail_guard_trial_candidate=True)
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags);assert hashlib.sha256(raw).hexdigest()==PIN
 rom=struct.unpack('<90112H',raw);writer=struct.unpack('<1480H',expected_image());fw=frame_words('ATL')[:400]
 f=import_font(FONT,size=14,codepoints=range(32,127));font=struct.unpack('<2003H',encode_font(f))
 m=Marker(8,0x10008,0,2,(1,2),1);expected_marker=m.prepare(8,0x10008,0,1,0,trusted=True,drained=True)
 records=[]
 for t in (0,1):
  text=[65] if t==0 else [65,84]
  records.extend([21079,t,8,8,1,t+1,0,len(text),*text,*[0]*(56-len(text))])
 a=AppMachine(expected_image(),GUI,editor_services=True,editor_open=True);surfaces=[]
 for ch in 'ATL':
  a.key(ord(ch));rgb=raster(a.frame,f,view_pitch=14);surfaces.append([v<<8|w for v,w in zip(rgb[::2],rgb[1::2])])
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for name,words in (('live_rom',rom),('writer',writer),('frame',fw),('font',font),('marker',m.pack()),('expected_marker',expected_marker.pack()),('pair',records),('back',surfaces[0]),('front',surfaces[1]),('expected_back',surfaces[2])):(d/(name+'.hex')).write_text(''.join(f'{v:04x}\n' for v in words))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/alias.name).read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  tb='tb_atlas_writer_tail_blit_gate'
  params={k:l[v][1] for k,v in (('GUI_PC','SHELL_APP_GUI_DRAW'),('SKIP_PC','SHELL_APP_GUI_DRAWN'),('FIX_PC','WR_PAIR_QUERY_FIXTURE'),('TAIL_PC','WR_TAIL_DRAW_DONE'),('TIMER_PC','TIMER_ISR'),('STOP_PC','WRITER_GATE_STOP'))}
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s',tb,*[f'-P{tb}.{k}={v}' for k,v in params.items()],'-o',str(exe),str(alias),*[str(hw/x) for x in ('atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_irq_controller.sv','blitter.sv',tb+'.sv')]],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');run(p.parse_args().iverilog_root.resolve())

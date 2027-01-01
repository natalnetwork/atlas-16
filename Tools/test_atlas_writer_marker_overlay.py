#!/usr/bin/env python3
"""Actual linked pure marker code in bank2, no active caller or allocation."""
import argparse,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
from hack_ref import Hack
from atlas_writer_marker_overlay import BASE,OLD,NEW,LAST
from test_atlas_protected_direct_launch import FONT,FLAGS,profile_source,build_rom
from test_atlas_writer_marker_transition import vectors,expected
import audit_atlas_writer_receipt_hooks as hooks
ROOT=Path(__file__).resolve().parents[1]
CANDIDATE_SHA='ac47f06845fd14a90a9a745e5dee702459808267f466bac706d1fc2bb762e600'
def a(x):return x-OLD+NEW
class CPU(Hack):
 def read(self,x):
  assert NEW<=x<=a(LAST),('read scope',x,self.pc);return super().read(x)
 def write(self,x,v):
  assert x in (a(12500),a(12517)) or a(12535)<=x<=a(12560),('write scope',x,self.pc);super().write(x,v)
def run(iv):
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True)
 s=profile_source(FONT,True);base=build_rom(s,**flags);candidate=build_rom(s,**flags,writer_marker_code_candidate=True)
 raw,_,l,r,g=candidate;assert hashlib.sha256(base[0]).hexdigest()==BASE and hashlib.sha256(raw).hexdigest()==CANDIDATE_SHA
 assert all(l[k]==v for k,v in base[2].items()) and g==base[4] and r['common_linked_words']==base[3]['common_linked_words']==24102
 start=l['WR_MARKER_CODE_START'][1];end=l['WR_MARKER_CODE_END'][1];lo=start+16384;hi=24576+2*8192+r['page2_words']
 assert lo==24576+2*8192+base[3]['page2_words']-2 and r['page2_words']==4410 and end-start==885 and hi<=24576+3*8192
 assert raw[:lo*2]==base[0][:lo*2] and raw[hi*2:]==base[0][hi*2:]
 assert l['WR_MARKER_TRANSITION'][0]==l['WR_MARKER_VALIDATE'][0]==2
 stop=l['SHELL_APP_GUI_OK'][1];rom=struct.unpack('<90112H',raw);cpu=CPU();rows=[];mx=0
 for old,inp in vectors():
  want=expected(old,inp);cpu.pc=l['WR_MARKER_TRANSITION'][1];cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[NEW:a(LAST)+1]=[0xbeef]*61;cpu.ram[a(12501):a(12517)]=old;cpu.ram[a(12520)]=stop;cpu.ram[a(12521):a(12535)]=inp
  for n in range(1500):
   cpu.step(rom[cpu.pc+16384 if cpu.pc>=24576 else cpu.pc])
   if cpu.pc==stop:break
  else:raise AssertionError(('linked marker timeout',cpu.pc))
  assert tuple(cpu.ram[a(12535):a(12552)])==want and cpu.ram[a(12501):a(12517)]==list(old) and cpu.ram[a(12520):a(12535)]==[stop,*inp]
  assert cpu.ram[a(12500)]==cpu.ram[a(12517)]==0 and not any(cpu.ram[a(12552):a(12561)])
  rows.append((*old,*inp,*want));mx=max(mx,n+1)
 print('PASS linked native marker bank2',len(rows),'functional cases max',mx,'retires',flush=True)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'rom.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in rows))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';src=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert src.count(old)==1;alias.write_text(src.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  tb='tb_atlas_writer_marker_overlay'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s',tb,f'-P{tb}.CASES={len(rows)}',f'-P{tb}.ENTRY={l["WR_MARKER_TRANSITION"][1]}',f'-P{tb}.RETURN_PC={stop}','-o',str(exe),str(alias),str(hw/(tb+'.sv'))],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
 oldbuild=hooks.native.build
 try:
  hooks.native.build=lambda *args,**kwargs:candidate
  report=hooks.run(expected_pin=CANDIDATE_SHA,expected_common=24102)
 finally:hooks.native.build=oldbuild
 prior=json.loads((ROOT/'Spec/atlas_writer_receipt_hooks_v1.json').read_text())
 for k in ('presented','observed_hook_counts','writer_graphics_entries','native_receipt_storage'):assert report[k]==prior[k]
 print('PASS unchanged ordinary actual GUI lifecycle; marker pure code page2',r['page2_words'],'words, free',8192-r['page2_words'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');run(p.parse_args().iverilog_root.resolve())

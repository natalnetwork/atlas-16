#!/usr/bin/env python3
"""Verify opt-in relocated helper code at actual page-4 addresses, not a call gate."""
import argparse,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
from hack_ref import Hack
from atlas_writer_damage_overlay import BASE_SHA,relocate,OLD,NEW,LAST
from test_atlas_protected_direct_launch import FONT,FLAGS,profile_source,build_rom
import test_atlas_writer_damage_row_pack as pack
import test_atlas_writer_glyph_row as glyph
import audit_atlas_writer_receipt_hooks as hooks
ROOT=Path(__file__).resolve().parents[1]
CANDIDATE_SHA="00455aa9c1d839a9d8b40daf049df4ea0b1d2503b8abab81c04455edba33be0b"
DELTA=OLD-NEW
def a(x):return x-DELTA
class Bound(Hack):
 def read(self,addr):
  assert NEW<=addr<=a(LAST),('read scope',addr,self.pc);return super().read(addr)
 def write(self,addr,v):
  assert NEW<=addr<=a(LAST),('write scope',addr,self.pc);super().write(addr,v)
def call(cpu,rom,pc,stop,limit):
 cpu.pc=pc;cpu.a=0x5aa5;cpu.d=0xface
 for j in range(limit):
  cpu.step(rom[cpu.pc+32768 if cpu.pc>=24576 else cpu.pc])
  if cpu.pc==stop:return j+1
 raise AssertionError(('linked helper timeout',pc,cpu.pc))
def run(iv):
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True)
 s=profile_source(FONT,True);base=build_rom(s,**flags);candidate=build_rom(s,**flags,writer_damage_code_candidate=True)
 raw,meta,l,r,g=candidate;assert hashlib.sha256(base[0]).hexdigest()==BASE_SHA and hashlib.sha256(raw).hexdigest()==CANDIDATE_SHA
 # All original labels and gate targets exactly stable; only unused page-4
 # words and the original segment guard are replaced by unreachable code.
 assert all(l[k]==v for k,v in base[2].items()) and g==base[4]
 assert r['common_linked_words']==base[3]['common_linked_words']==23746
 start=l['WR_DAMAGE_CODE_START'][1];end=l['WR_DAMAGE_CODE_END'][1]
 lo=start+32768;hi=24576+4*8192+r['page4_words']
 assert lo==24576+4*8192+base[3]['page4_words']-2 and hi<=24576+5*8192 and l['WR_DAMAGE_CODE_START'][0]==l['WR_DAMAGE_CODE_END'][0]==4
 assert raw[:lo*2]==base[0][:lo*2] and raw[hi*2:]==base[0][hi*2:]
 assert r['page4_words']==5398 and end-start==2443
 assert all(l[k][0]==4 for k in ('DIRTY_WORD','WD_PACKET_DECODE','DIRTY_PACKET_WORD','WR_CAPTURE_STORE','WR_FONT_CAPTURE','WR_FONT_COMPARE','WR_GLYPH_ROW','WR_DAMAGE_ROW','WR_DAMAGE_ADDRESS','WR_DAMAGE_ROW_PACK'))
 try:relocate('@12410\nM=0\n',((12000,12012),))
 except ValueError:pass
 else:raise AssertionError('out-of-contract relocation accepted')
 stop=l['SHELL_APP_GUI_OK'][1];assert l['SHELL_APP_GUI_OK'][0] is None
 rom=struct.unpack('<90112H',raw);cpu=Bound();pack_rows=[];max_pack=max_glyph=0
 for v in pack.vectors():
  e=pack.expected(v);cpu.ram[NEW:a(LAST)+1]=[0xbeef]*(LAST-OLD+1);cpu.ram[a(12330)]=stop;cpu.ram[a(12311):a(12314)]=v[:3];cpu.ram[a(12203):a(12215)]=v[3:]
  max_pack=max(max_pack,call(cpu,rom,l['WR_DAMAGE_ROW_PACK'][1],stop,12000))
  assert tuple(cpu.ram[a(12331):a(12399)])==e and cpu.ram[a(12330)]==stop
  assert cpu.ram[a(12311):a(12314)]==list(v[:3]) and cpu.ram[a(12203):a(12215)]==list(v[3:]) and all(x==0 for x in cpu.ram[a(12399):a(LAST)+1])
  pack_rows.append((*v,*e))
 for v in glyph.cases():
  e=glyph.reference(v);cpu.ram[NEW:a(LAST)+1]=[0xbeef]*(LAST-OLD+1);cpu.ram[a(12290)]=stop;cpu.ram[a(12291):a(12299)]=v
  max_glyph=max(max_glyph,call(cpu,rom,l['WR_GLYPH_ROW'][1],stop,500))
  assert tuple(cpu.ram[a(12299):a(12302)])==e and cpu.ram[a(12290)]==stop and cpu.ram[a(12291):a(12299)]==list(v) and all(x==0 for x in cpu.ram[a(12302):a(12309)])
 print('PASS linked page4 relocated pure row pack',len(pack_rows),'cases max',max_pack,'retired; glyph',len(glyph.cases()),'cases max',max_glyph,flush=True)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'rom.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in pack_rows))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';src=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert src.count(old)==1;alias.write_text(src.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_damage_overlay',f'-Ptb_atlas_writer_damage_overlay.CASES={len(pack_rows)}',f'-Ptb_atlas_writer_damage_overlay.ENTRY={l["WR_DAMAGE_ROW_PACK"][1]}',f'-Ptb_atlas_writer_damage_overlay.RETURN_PC={stop}','-o',str(exe),str(alias),str(hw/'tb_atlas_writer_damage_overlay.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
 # Run ordinary actual guest lifecycle unchanged on appended ROM; no
 # synthetic calls through the live shell. Existing exact raster oracle.
 oldbuild=hooks.native.build;oldpin=hooks.GUI_PIN
 try:
  hooks.native.build=lambda *args,**kwargs:candidate;hooks.GUI_PIN=CANDIDATE_SHA
  report=hooks.run(expected_pin=CANDIDATE_SHA)
 finally:hooks.native.build=oldbuild;hooks.GUI_PIN=oldpin
 report['rom_sha256']=BASE_SHA;report['page4_free']=8192-base[3]['page4_words']
 assert report==json.loads((ROOT/'Spec/atlas_writer_receipt_hooks_v1.json').read_text())
 print('PASS ordinary pinned GUI lifecycle unchanged; candidate page4 uses',r['page4_words'],'words, free',8192-r['page4_words'],'common unchanged',flush=True)
 print('PASS candidate is source-only; no caller, scratch reservation, bank grant or programming image',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');run(p.parse_args().iverilog_root.resolve())

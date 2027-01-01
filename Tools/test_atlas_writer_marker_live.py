#!/usr/bin/env python3
"""Actual native pre/post full-render marker tracking; no valid receipts."""
import hashlib,json,struct
from pathlib import Path
from test_atlas_protected_direct_launch import FONT,FLAGS,profile_source,build_rom
from atlas_writer_marker_state import Marker
from atlas_writer_marker_live import MARKER,SHARED,PRE,GOOD,BAD
from atlas_dos_snapshot_integration import EVENT
from build_atlas_os_overlay_candidate import SELECTOR,SCRATCH
import audit_atlas_writer_receipt_hooks as hooks
ROOT=Path(__file__).resolve().parents[1]
PIN='8c41b7fac6a9c5970325811e6c3a246378713b431293e8dfc852c62daa668428'
Original=hooks.Trace
instances=[];inject=False
allowed={*SHARED,SELECTOR,SCRATCH,*range(5500,5562),*range(MARKER,MARKER+16)}
class Trace(Original):
 def __init__(self,*a):
  super().__init__(*a);self.marker_scope=None;self.markers=[];self.mut=None;instances.append(self)
  self.extra={(self.labels[k][0],self.labels[k][1]):k for k in ('WR_MARKER_PAGE','WR_MARKER_STORED','WR_MARKER_SCRUBBED','WR_MARKER_COMMON_RETURN','WR_MARKER_PRE_RESUME','WR_MARKER_SKIP_DONE')}
 def read(self,a):
  a&=32767
  if self.marker_scope is not None:assert not 28672<=a<=32767,('unexpected external marker read',a,self.pc)
  return super().read(a)
 def write(self,a,v):
  a&=32767
  if self.marker_scope is not None:assert a in allowed,('unexpected marker gate write',a,self.pc)
  super().write(a,v)
 def step_native(self):
  sig=(self.sel if self.pc>=24576 else None,self.pc);name=self.watch.get(sig);extra=self.extra.get(sig)
  if name=='SHELL_APP_GUI_OK' and inject and self.phase=='warm-edit':
   self.mut=(3738,self.ram[3738]);self.ram[3738]=1
  if extra=='WR_MARKER_PAGE':
   assert self.marker_scope is None;self.marker_scope=dict(bank=self.bank,sectors=len(self.requests),event=self.ram[EVENT],start=self.steps)
  if extra=='WR_MARKER_STORED':
   assert self.marker_scope is not None;marker=Marker.parse(self.ram[MARKER:MARKER+16]);op=self.ram[5521]
   assert marker and marker.owner==self.ram[3610] and marker.epoch==(0x10000|marker.owner) and marker.gens==(0,0)
   if op==1:assert self.ram[EVENT]==PRE and marker.pending==1-self.ram[13722] and marker.front==self.ram[13722]
   else:assert op in (0,7) and marker.pending is None and marker.font==self.ram[3001] and marker.front==self.ram[13722]
   self.markers.append(dict(phase=self.phase,event=self.ram[EVENT],op=op,gen=marker.generation,front=marker.front,pending=marker.pending,font=marker.font))
  if extra=='WR_MARKER_SCRUBBED':
   assert self.marker_scope is not None and not any(self.ram[5500:5562])
  if extra=='WR_MARKER_COMMON_RETURN':
   p=self.marker_scope;assert p is not None and self.bank==p['bank'] and len(self.requests)==p['sectors']
   self.marker_scope=None
  if extra=='WR_MARKER_SKIP_DONE' and self.mut:
   addr,value=self.mut;self.ram[addr]=value;self.mut=None
   assert not self.ram[MARKER+6] and not self.ram[MARKER+12]
  super().step_native()
def run():
 global inject
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True,writer_marker_code_candidate=True,writer_marker_live_candidate=True)
 candidate=build_rom(profile_source(FONT,True),**flags);raw,meta,l,r,g=candidate
 assert hashlib.sha256(raw).hexdigest()==PIN and (r['common_linked_words'],r['page2_words'])==(24527,5085)
 old=hooks.native.build;oldtrace=hooks.Trace
 try:
  hooks.native.build=lambda *args,**kwargs:candidate;hooks.Trace=Trace
  for inject in (False,True):
   instances.clear();report=hooks.run(expected_pin=PIN,expected_common=24527)
   m=instances[0];assert m.marker_scope is None and m.mut is None and not any(m.ram[MARKER:MARKER+16])
   # First proof begins at generation0; successive same-font GUI edits
   # prepare before draw and rebind after full present, with no validity.
   assert m.markers[0]['op']==0 and m.markers[0]['gen']==0
   assert all(v['gen']>=u['gen'] for u,v in zip(m.markers,m.markers[1:]))
   assert any(q['phase']=='first-edit' and q['op']==1 and q['gen']==1 for q in m.markers)
   base=json.loads((ROOT/'Spec/atlas_writer_receipt_hooks_v1.json').read_text())
   for key in ('presented','observed_hook_counts','writer_graphics_entries','native_receipt_storage'):assert report[key]==base[key],key
   print('PASS native marker actual GUI lifecycle', 'busy doc skipped' if inject else 'normal',json.dumps(m.markers,sort_keys=True),flush=True)
 finally:hooks.native.build=old;hooks.Trace=oldtrace;inject=False
 # Full font-resource and exact raster validation on candidate with real
 # queue-phase marker, forged old marker must be cleared at launch first.
 from package_atlas_native_boot_disk import content
 from test_atlas_protected_app_errors import build_image,frame,import_font
 from atlas_atx3_gui_font import encode_font
 from atlas_app import AppMachine,GUI,TEXT
 from test_atx3_banked import frame_ddr
 from test_atx3_gui_render import raster
 from test_atx3_text_render import expected as text_expected
 from test_atlas_protected_terminal_modal import expected_frame
 fonts=[import_font(FONT.with_name(n),size=14,codepoints=range(32,127)) for n in ('FreeSans.ttf','FreeMono.ttf','FreeSerif.ttf')];blobs=[encode_font(f) for f in fonts]
 files=content(FONT);files.update({'MONO.FNT':blobs[1],'SERIF.FNT':blobs[2]});disk=build_image(files)
 assert hashlib.sha256(disk).hexdigest()=='5485caf62269d749f19e24701006c2441a07f4416432103641ae0736897d0190'
 m=Trace(raw,l,disk,fonts[0]);m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0
 m.ram[MARKER:MARKER+16]=Marker(8,0x10008,0,999,(998,999),1).pack()
 m.phase='launch';m.click(390,300);m.until_app()
 app=AppMachine(files['WRITER.ATX'],GUI,editor_services=True,editor_open=True);active=0;seq=4
 def exact():
  assert frame_ddr(m,m.ram[2806])==app.frame and m.ram[14109]==2 and m.ram[3610]!=0
  if app.frame.mode==GUI:assert frame(m)==raster(app.frame,fonts[active],view_pitch=14)
  else:assert m.text_front==text_expected(app.frame)
 assert m.markers[0]['gen']==0
 def key(code,phase,mode):
  m.phase=phase;before=m.ram[24];m.keyboard=code;m.poll();m.keyboard=0
  for _ in range(25000):
   m.poll()
   if m.ram[24]!=before and m.ram[155]==14 and m.ram[2805]==mode and m.mode==(mode==GUI) and m.ram[2785]==1:break
  else:raise AssertionError(('key timeout',phase))
  exact()
 def choose(i,x,phase):
  nonlocal seq,active
  m.phase=phase;oldslot=m.ram[3001];oldrequests=len(m.requests)
  for b in (0,1,0):
   m.sample=(x,40,0x8000|b,0xc000|seq);seq+=1;m.poll()
  for _ in range(25000):
   m.poll()
   if m.ram[3001]!=oldslot and m.ram[14460]==0 and m.ram[155]==14 and m.ram[2785]==1:break
  else:raise AssertionError(('font switch timeout',phase))
  active=i;assert len(m.requests)>oldrequests and struct.pack('<2003H',*m.fonts[213+m.ram[3001]][:2003])==blobs[i]
  exact()
 exact();app.key(65);key(65,'first-edit',GUI);app.key(84);key(84,'warm-edit',GUI)
 choose(1,370,'font-mono');choose(2,450,'font-serif');choose(0,300,'font-sans')
 app.switch(TEXT);key(141,'f1-text',TEXT);assert not m.ram[MARKER+6] and not m.ram[MARKER+12]
 app.switch(GUI);key(141,'f1-graphics',GUI)
 m.phase='close';m.close_app();assert not any(m.ram[MARKER:MARKER+16]) and frame(m)==expected_frame()[0]
 assert all(v['gen']>=u['gen'] for u,v in zip(m.markers,m.markers[1:])) 
 for phase in ('font-mono','font-serif','font-sans'):assert any(q['phase']==phase and q['op']==7 for q in m.markers)
 print('PASS actual font changes and owner lifetime, forged pre-launch marker discarded, generation monotonic',json.dumps(m.markers,sort_keys=True),flush=True)
 print('PASS actual candidate marker permanently zero receipt-validity, no bank222 write or grant',flush=True)
if __name__=='__main__':run()

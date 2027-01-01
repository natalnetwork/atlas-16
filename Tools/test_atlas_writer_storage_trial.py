#!/usr/bin/env python3
"""Actual native Writer synthetic storage trial; never a physical bank grant."""
import hashlib,struct
from test_atlas_protected_direct_launch import FONT,FLAGS,profile_source,build_rom
from test_atlas_protected_app_errors import build_image,frame,import_font
from package_atlas_native_boot_disk import content
from atlas_app import AppMachine,GUI,TEXT
from test_atx3_banked import frame_ddr
from test_atx3_gui_render import raster
from test_atlas_protected_terminal_modal import expected_frame
from atlas_writer_marker_state import Marker
from atlas_writer_marker_live import MARKER
from atlas_writer_render_frame import STATUS
from audit_atlas_writer_receipt_hooks import Trace as Native
from atlas_atx3_gui_font import encode_font
FIXTURE=(6001,6002,6003)
MAGIC=0x5b22
class Trace(Native):
 def __init__(self,*args,approve=False,tamper=False):
  super().__init__(*args);self.approve=approve;self.tamper=tamper;self.synthetic=[0xface]*4096;self.stores=[];self.reads_trial=[];self.scope=None;self.oldbank=None
  self.extra={(self.labels[k][0],self.labels[k][1]):k for k in ('WR_RENDER_FRAME_OBSERVED','WR_RENDER_FRAME_SCRUBBED')}
 def read(self,a):
  a&=32767
  if 28672<=a<=32767 and self.bank&0x3fff==222:
   assert self.scope is not None and self.bank==0x40de
   off=a-28672;self.reads_trial.append((self.phase,off));return self.synthetic[off]
  return super().read(a)
 def write(self,a,v):
  a&=32767;v&=65535
  if a==0x6430 and v&0x3fff==222:
   assert self.scope is not None and v in (222,0x40de);self.bank=v;return
  if 28672<=a<=32767 and self.bank&0x3fff==222:
   assert self.scope is not None and self.bank==222
   off=a-28672;target=self.scope.pending
   assert 200<=off<2203 or target*8<=off<target*8+8 or 32+target*56<=off<32+target*56+56
   self.synthetic[off]=v;self.stores.append((self.phase,off,v));return
  super().write(a,v)
 def step_native(self):
  name=self.extra.get((self.sel if self.pc>=24576 else None,self.pc))
  if name=='WR_RENDER_FRAME_OBSERVED':
   assert self.scope is None
   if self.ram[STATUS]==0 and self.phase in ('first','second'):
    m=Marker.parse(self.ram[MARKER:MARKER+16]);assert m.pending==self.ram[13722] and not any(m.gens)
    if self.approve:
     self.ram[6001:6004]=[MAGIC,0xffff^MAGIC,m.owner]
     if self.tamper:self.ram[6003]=m.owner+1
     else:self.scope=m;self.oldbank=self.bank
  if name=='WR_RENDER_FRAME_SCRUBBED' and self.scope is not None:
   assert self.bank==self.oldbank
   assert not any(self.ram[5540:5693]) and not any(self.ram[6001:6004])
   self.scope=None
  super().step_native()
def run():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True,writer_marker_code_candidate=True,writer_marker_live_candidate=True)
 flags["writer_storage_trial_candidate"]=True
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags)
 assert hashlib.sha256(raw).hexdigest()=='61ce45597680fa05d731557942c73bafa8f6ead8f85b0c963dbf61e822f73b33'
 assert (r['common_linked_words'],r['page4_words'])==(24527,8062)
 print('candidate',hashlib.sha256(raw).hexdigest(),r['common_linked_words'],r['page4_words'],flush=True)
 f=import_font(FONT,size=14,codepoints=range(32,127));font_words=list(struct.unpack('<2003H',encode_font(f)))
 files=content(FONT);disk=build_image(files)
 for approve,tamper in ((False,False),(True,True),(True,False)):
  m=Trace(raw,l,disk,f,approve=approve,tamper=tamper);m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0
  m.phase='launch';m.click(390,300);m.until_app();app=AppMachine(files['WRITER.ATX'],GUI,editor_services=True,editor_open=True)
  def exact():
   assert frame_ddr(m,m.ram[2806])==app.frame and frame(m)==raster(app.frame,f,view_pitch=14)
  exact()
  for phase,key in [('first',65),('second',84)]:
   app.key(key);m.phase=phase;before=m.ram[24];m.keyboard=key;m.poll();m.keyboard=0
   for _ in range(25000):
    m.poll()
    if m.ram[24]!=before and m.ram[155]==14 and m.ram[2785]==1:break
   else:raise AssertionError('key timeout')
   exact();marker=Marker.parse(m.ram[MARKER:MARKER+16]);assert marker.pending is None and not any(marker.gens)
   if approve and not tamper:
    target=marker.front;text=list(map(ord,app.frame.view.text));header=[21079,target,marker.owner,marker.epoch&65535,marker.epoch>>16,marker.generation&65535,marker.generation>>16,len(text)]
    base=32+target*56
    assert m.synthetic[200:2203]==font_words,'missing native font snapshot'
    assert m.synthetic[target*8:target*8+8]==header,'missing native receipt header'
    assert m.synthetic[base:base+56]==text+[0]*(56-len(text)),'missing native receipt text'
    assert len([w for w in m.stores if w[0]==phase])==2003+64
   else:assert not m.stores and not m.reads_trial and all(w==0xface for w in m.synthetic)
   assert not any(m.ram[6001:6004]),'fixture not scrubbed'
  m.phase='close';m.close_app();assert frame(m)==expected_frame()[0] and not any(m.ram[MARKER:MARKER+16])
  print('PASS actual native full draw + synthetic storage only',approve,tamper,len(m.stores),'writes',len(m.reads_trial),'reads',flush=True)
if __name__=='__main__':run()

#!/usr/bin/env python3
"""Actual native retained-tail trial over repeated keys, fallback and fonts."""
import hashlib,struct
from test_atlas_writer_storage_trial import Trace as Trial,Native,FONT,FLAGS,profile_source,build_rom,content,build_image,frame,import_font,AppMachine,GUI,frame_ddr,raster,expected_frame,Marker,MARKER,STATUS,MAGIC,encode_font
from test_atlas_graphics_execute import A,B,SPAN
class Trace(Trial):
 def __init__(self,*args):
  super().__init__(*args);self.fast=[];self.font_pack=args[-1];self.pair_reads=0;self.post_reads=0
  self.pre={(self.labels[k][0],self.labels[k][1]):k for k in ('WR_PAIR_QUERY_FIXTURE','WR_PAIR_QUERY_OBSERVED','WR_PAIR_QUERY_SCRUBBED','WR_TAIL_DRAW_DONE')}
 def step_native(self):
  sig=(self.sel if self.pc>=24576 else None,self.pc);name=self.extra.get(sig);pre=self.pre.get(sig)
  if pre=='WR_PAIR_QUERY_FIXTURE' and self.phase.startswith('key'):
   marker=Marker.parse(self.ram[MARKER:MARKER+16]);assert marker.pending is None and all(marker.gens)
   self.ram[6006:6009]=[0x5b23,0xa4dc,marker.owner];self.scope=marker;self.oldbank=self.bank
  if pre=='WR_PAIR_QUERY_OBSERVED':
   assert self.scope is not None and self.scope.pending is None and self.bank==self.oldbank and self.ram[5660]==0
   self.pair_reads+=1;self.scope=None
  if pre=='WR_PAIR_QUERY_SCRUBBED':assert self.scope is None and not any(self.ram[5650:5853])
  if pre=='WR_TAIL_DRAW_DONE':
   assert self.ram[13744]==1 and self.ram[13721]==1-self.ram[13722]
   base=A if self.ram[13721]==0 else B;actual=bytes(v for i in range(SPAN) for v in (self.writes[base+i]>>8,self.writes[base+i]&255))
   assert actual==raster(frame_ddr(self,self.ram[2806]),self.font_pack,view_pitch=14)
   self.fast.append(self.phase)
  if name=='WR_RENDER_FRAME_OBSERVED' and self.ram[STATUS]==0 and self.phase.startswith('key'):
   marker=Marker.parse(self.ram[MARKER:MARKER+16])
   if marker is not None and marker.pending is not None:
    assert marker.pending==self.ram[13722]
    self.ram[6001:6004]=[MAGIC,0xffff^MAGIC,marker.owner];self.scope=marker;self.oldbank=self.bank;self.post_reads+=1
  if name=='WR_RENDER_FRAME_SCRUBBED' and self.scope is not None:
   assert self.bank==self.oldbank and not any(self.ram[5540:5693]) and not any(self.ram[6001:6006]);self.scope=None
  Native.step_native(self)
def run():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True,writer_marker_code_candidate=True,writer_marker_live_candidate=True,writer_storage_trial_candidate=True,writer_storage_commit_trial_candidate=True,writer_pair_live_trial_candidate=True,writer_predraw_fullproof_trial_candidate=True,writer_tail_blit_trial_candidate=True,writer_tail_guard_trial_candidate=True)
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags);assert hashlib.sha256(raw).hexdigest()=='e140341e943bbd49e6b1f1a963d01f6385a9eddff5d09053d55da43827eb3a5d'
 fonts=[import_font(FONT.with_name(n),size=14,codepoints=range(32,127)) for n in ('FreeSans.ttf','FreeMono.ttf','FreeSerif.ttf')];blobs=[encode_font(f) for f in fonts];files=content(FONT);files.update({'MONO.FNT':blobs[1],'SERIF.FNT':blobs[2]});disk=build_image(files)
 m=Trace(raw,l,disk,fonts[0]);m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0;m.phase='launch';m.click(390,300);m.until_app()
 app=AppMachine(files['WRITER.ATX'],GUI,editor_services=True,editor_open=True);active=0;seq=4;index=0
 def exact():assert frame_ddr(m,m.ram[2806])==app.frame and frame(m)==raster(app.frame,fonts[active],view_pitch=14)
 def key(code,should_fast):
  nonlocal index
  index+=1;app.key(code);m.phase='key'+str(index);oldfast=len(m.fast);before=m.ram[24];start=m.steps;m.keyboard=code;m.poll();m.keyboard=0
  for _ in range(25000):
   m.poll()
   if m.ram[24]!=before and m.ram[155]==14 and m.ram[2785]==1:break
  else:raise AssertionError('key timeout')
  exact();assert len(m.fast)==oldfast+int(should_fast),(index,code,should_fast,m.fast)
  print('KEY',index,chr(code) if code>=32 else code,'fast',should_fast,'retires',m.steps-start,flush=True)
 def choose(i,x):
  nonlocal seq,active
  m.phase='font'+str(i);oldslot=m.ram[3001]
  for b in (0,1,0):m.sample=(x,40,0x8000|b,0xc000|seq);seq+=1;m.poll()
  for _ in range(25000):
   m.poll()
   if m.ram[3001]!=oldslot and m.ram[14460]==0 and m.ram[155]==14 and m.ram[2785]==1:break
  else:raise AssertionError('font switch timeout')
  active=i;m.font_pack=fonts[i];exact();assert not m.ram[MARKER+6]
 exact()
 for j,ch in enumerate('ATLAS16'):key(ord(ch),j>=2)
 key(8,False)
 for j,ch in enumerate(' HELLO'):key(ord(ch),j>=1)
 choose(1,370)
 for j,ch in enumerate(' WORLD'):key(ord(ch),j>=2)
 choose(2,450)
 for j,ch in enumerate(' ATLAS'):key(ord(ch),j>=2)
 assert len(m.fast)==5+5+4+4
 m.phase='close';m.close_app();assert frame(m)==expected_frame()[0] and not any(m.ram[MARKER:MARKER+16])
 print('PASS continuous native Writer',index,'keys',len(m.fast),'fast exact frames',m.pair_reads,'pair reads',m.post_reads,'captures',flush=True)
if __name__=='__main__':run()

#!/usr/bin/env python3
"""Actual native pre-draw synthetic pair read; still full-draw fallback."""
import hashlib,struct
from test_atlas_writer_storage_commit import Trace as CommitTrace
from test_atlas_writer_storage_trial import Native,FONT,FLAGS,profile_source,build_rom,content,build_image,frame,import_font,AppMachine,GUI,frame_ddr,raster,expected_frame,Marker,MARKER,STATUS,MAGIC,encode_font
class Trace(CommitTrace):
 def __init__(self,*args,read_witness=True,damage=False):
  super().__init__(*args,approve=True);self.read_witness=read_witness;self.damage=damage;self.pairs=[];self.pair_scope=None;self.pair_old=None
  self.pre={ (self.labels[k][0],self.labels[k][1]):k for k in ('WR_PAIR_QUERY_FIXTURE','WR_PAIR_QUERY_OBSERVED','WR_PAIR_QUERY_SCRUBBED') if k in self.labels}
 def step_native(self):
  sig=(self.sel if self.pc>=24576 else None,self.pc);name=self.extra.get(sig);pre=self.pre.get(sig)
  if pre=='WR_PAIR_QUERY_FIXTURE':
   assert not any(self.ram[6006:6009])
   marker=Marker.parse(self.ram[MARKER:MARKER+16]);assert marker.pending is None
   if self.phase=='third' and self.read_witness:
    assert marker.gens==(1,2) and marker.front==1
    self.ram[6006:6009]=[0x5b23,0xa4dc,marker.owner]
    if self.damage:self.synthetic[142]=0x1234 # front text padding
    self.pair_scope=marker;self.scope=marker;self.pair_old=self.bank
  if pre=='WR_PAIR_QUERY_OBSERVED':
   marker=self.pair_scope;assert marker and self.bank==self.pair_old and Marker.parse(self.ram[MARKER:MARKER+16])==marker
   status=self.ram[5660];records=[]
   for t in (0,1):records+=self.synthetic[8*t:8*t+8]+self.synthetic[32+56*t:32+56*(t+1)]
   assert status==(1 if self.damage else 0) and self.ram[5661:5789]==([0]*128 if self.damage else records)
   self.pairs.append((status,marker.gens));self.pair_scope=None;self.scope=None
  if pre=='WR_PAIR_QUERY_SCRUBBED':
   assert self.pair_scope is None and not any(self.ram[5650:5800]) and not any(self.ram[6006:6011])
  # Third actual post-present storage fixture, same existing verified path.
  if name=='WR_RENDER_FRAME_OBSERVED' and self.phase=='third' and self.ram[STATUS]==0:
   marker=Marker.parse(self.ram[MARKER:MARKER+16]);assert marker.pending==self.ram[13722]
   self.ram[6001:6004]=[MAGIC,0xffff^MAGIC,marker.owner];self.scope=marker;self.oldbank=self.bank
   Native.step_native(self);return
  super().step_native()
def run():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True,writer_marker_code_candidate=True,writer_marker_live_candidate=True,writer_storage_trial_candidate=True,writer_storage_commit_trial_candidate=True)
 flags['writer_pair_live_trial_candidate']=True
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags)
 assert hashlib.sha256(raw).hexdigest()=='42b3df04d47b90105b38632e096d2ac3385d3ffd72c5d21fbe4a349197675d23'
 assert (r['common_linked_words'],r['page2_words'])==(24546,6144)
 print('candidate',hashlib.sha256(raw).hexdigest(),r['common_linked_words'],r['page2_words'],flush=True)
 f=import_font(FONT,size=14,codepoints=range(32,127));files=content(FONT);disk=build_image(files)
 for read_witness,damage in ((True,False),(False,False),(True,True)):
  m=Trace(raw,l,disk,f,read_witness=read_witness,damage=damage);m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0;m.phase='launch';m.click(390,300);m.until_app()
  app=AppMachine(files['WRITER.ATX'],GUI,editor_services=True,editor_open=True)
  def exact():assert frame_ddr(m,m.ram[2806])==app.frame and frame(m)==raster(app.frame,f,view_pitch=14)
  exact()
  for phase,k in [('first',65),('second',84),('third',76)]:
   app.key(k);m.phase=phase;before=m.ram[24];m.keyboard=k;m.poll();m.keyboard=0
   for _ in range(25000):
    m.poll()
    if m.ram[24]!=before and m.ram[155]==14 and m.ram[2785]==1:break
   else:raise AssertionError('key timeout')
   exact()
   marker=Marker.parse(m.ram[MARKER:MARKER+16]);assert marker.pending is None and marker.gens[marker.front]==marker.generation
  assert m.pairs==([(1 if damage else 0,(1,2))] if read_witness else []),'missing pre-draw receipt pair proof'
  assert marker.gens==((3,0) if damage else (3,2))
  assert len([q for q in m.reads_trial if q[0]=='third'])==(4070+128 if damage else 2067+(128 if read_witness else 0))
  assert len([q for q in m.stores if q[0]=='third'])==(2067 if damage else 64)
  m.phase='close';m.close_app();assert frame(m)==expected_frame()[0] and not any(m.ram[MARKER:MARKER+16])
  print('PASS actual pre-draw pair read',read_witness,damage,m.pairs,'full raster unchanged',flush=True)
if __name__=='__main__':run()

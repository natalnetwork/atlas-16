#!/usr/bin/env python3
"""Synthetic retained-tail guard: generation exhaustion and draw failures."""
from test_atlas_writer_tail_blit import Trace as TailTrace
from test_atlas_writer_receipt_pair_live import Native,FONT,FLAGS,profile_source,build_rom,content,build_image,frame,import_font,AppMachine,GUI,frame_ddr,raster,expected_frame,Marker,MARKER,STATUS
class Stop(Exception):pass
class Trace(TailTrace):
 def __init__(self,*args,overflow=False):
  super().__init__(*args);self.overflow=overflow;self.fault_injected=False;self.old_front_image=None
  self.paper=(self.labels['WR_TAIL_PAPER_DONE'][0],self.labels['WR_TAIL_PAPER_DONE'][1])
 def step_native(self):
  sig=(self.sel if self.pc>=24576 else None,self.pc)
  if self.pc==self.labels['WRITER_GATE_STOP'][1]:
   if self.overflow:raise AssertionError('generation exhaustion must fall back, not trap')
   assert self.fault_injected and self.ram[13744]==0 and frame(self)==self.old_front_image
   assert not any(self.ram[5860:5874]) and not any(self.ram[5500:5562]),'deterministic draw fault must scrub'
   m=Marker.parse(self.ram[MARKER:MARKER+16]);assert m.pending is not None and m.gens[m.pending]==0 and m.front==self.ram[13722]
   raise Stop
  if self.phase=='third' and sig==self.paper and not self.overflow:
   self.old_front_image=frame(self);self.ram[13723]=4;self.fault_injected=True
  if self.phase=='third' and self.overflow and self.extra.get(sig)=='WR_RENDER_FRAME_OBSERVED':
   # Generation overflow was independently denied before draw. No
   # capture witness for that event; it cannot establish a receipt.
   Native.step_native(self);return
  mutate=self.phase=='third' and self.overflow and self.pre.get(sig)=='WR_PAIR_QUERY_FIXTURE'
  super().step_native()
  if mutate:
   marker=Marker(8,0x10008,0,0xffffffff,(0xfffffffe,0xffffffff),1)
   self.ram[MARKER:MARKER+16]=marker.pack();self.ram[5501:5517]=marker.pack()
   self.synthetic[5:7]=[65534,65535];self.synthetic[13:15]=[65535,65535]
   self.pair_scope=marker;self.scope=marker
def run():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True,writer_marker_code_candidate=True,writer_marker_live_candidate=True,writer_storage_trial_candidate=True,writer_storage_commit_trial_candidate=True,writer_pair_live_trial_candidate=True,writer_predraw_fullproof_trial_candidate=True,writer_tail_blit_trial_candidate=True)
 flags['writer_tail_guard_trial_candidate']=True
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags)
 import hashlib
 assert hashlib.sha256(raw).hexdigest()=='e140341e943bbd49e6b1f1a963d01f6385a9eddff5d09053d55da43827eb3a5d'
 assert (r['common_linked_words'],r['page2_words'],r['page4_words'])==(24566,7771,8082)
 f=import_font(FONT,size=14,codepoints=range(32,127));files=content(FONT);disk=build_image(files)
 for overflow in (True,False):
  m=Trace(raw,l,disk,f,overflow=overflow);m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0;m.phase='launch';m.click(390,300);m.until_app()
  app=AppMachine(files['WRITER.ATX'],GUI,editor_services=True,editor_open=True)
  def exact():assert frame_ddr(m,m.ram[2806])==app.frame and frame(m)==raster(app.frame,f,view_pitch=14)
  exact()
  for phase,k in [('first',65),('second',84),('third',76)]:
   app.key(k);m.phase=phase;before=m.ram[24];m.keyboard=k
   try:
    m.poll();m.keyboard=0
    for _ in range(25000):
     m.poll()
     if m.ram[24]!=before and m.ram[155]==14 and m.ram[2785]==1:break
    else:raise AssertionError('key timeout')
   except Stop:
    assert not overflow and phase=='third' and not m.fast
    print('PASS deterministic back-draw error fail-stop; no present; scratch clean',flush=True)
    break
   exact()
  if overflow:
   mkr=Marker.parse(m.ram[MARKER:MARKER+16]);assert mkr.generation==0xffffffff and not any(mkr.gens) and mkr.pending is None and not m.fast
   m.phase='close';m.close_app();assert frame(m)==expected_frame()[0]
   print('PASS exhausted generation safely uses ordinary full draw, exact raster',flush=True)
if __name__=='__main__':run()

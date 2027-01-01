#!/usr/bin/env python3
"""Actual native 2-character retained back-surface fill/glyph/caret trial."""
import argparse,hashlib
from test_atlas_writer_predraw_fullproof import Trace as ProofTrace
from test_atlas_writer_storage_trial import FONT,FLAGS,profile_source,build_rom,content,build_image,frame,import_font,AppMachine,GUI,frame_ddr,raster,expected_frame,Marker,MARKER
from test_atlas_graphics_execute import A,B,SPAN
class Trace(ProofTrace):
 def __init__(self,*args):
  super().__init__(*args);self.fast=[];self.font_pack=args[-1]
  self.tail={(self.labels[k][0],self.labels[k][1]):k for k in ('WR_TAIL_DRAW_DONE',) if k in self.labels}
 def step_native(self):
  sig=(self.sel if self.pc>=24576 else None,self.pc)
  if self.tail.get(sig)=='WR_TAIL_DRAW_DONE':
   assert self.ram[13744]==1 and self.ram[13721]==1-self.ram[13722]
   base=A if self.ram[13721]==0 else B;actual=bytes(v for i in range(SPAN) for v in (self.writes[base+i]>>8,self.writes[base+i]&255))
   assert actual==raster(frame_ddr(self,self.ram[2806]),self.font_pack,view_pitch=14),'exact back surface prior to present'
   self.fast.append(self.phase)
  super().step_native()
def run(guard=False):
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True,writer_marker_code_candidate=True,writer_marker_live_candidate=True,writer_storage_trial_candidate=True,writer_storage_commit_trial_candidate=True,writer_pair_live_trial_candidate=True,writer_predraw_fullproof_trial_candidate=True)
 f=import_font(FONT,size=14,codepoints=range(32,127));files=content(FONT);disk=build_image(files)
 reports=[]
 def lifecycle(candidate,third):
  raw,_,l,r,_=candidate
  m=Trace(raw,l,disk,f);m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0;m.phase='launch';m.click(390,300);m.until_app()
  app=AppMachine(files['WRITER.ATX'],GUI,editor_services=True,editor_open=True)
  def exact():assert frame_ddr(m,m.ram[2806])==app.frame and frame(m)==raster(app.frame,f,view_pitch=14)
  exact();steps=[]
  for phase,k in [('first',65),('second',84),('third',third),('fourth',65)]:
   app.key(k);m.phase=phase;before=m.ram[24];start=m.steps;m.keyboard=k;m.poll();m.keyboard=0
   for _ in range(25000):
    m.poll()
    if m.ram[24]!=before and m.ram[155]==14 and m.ram[2785]==1:break
   else:raise AssertionError('key timeout')
   exact();steps.append(m.steps-start)
   if phase=='third':
    assert m.ram[13744]==0 and m.ram[13747]==0
  m.phase='close';m.close_app();assert frame(m)==expected_frame()[0]
  return m,steps
 base=build_rom(profile_source(FONT,True),**flags)
 old,oldsteps=lifecycle(base,76);assert not old.fast
 flags['writer_tail_blit_trial_candidate']=True
 if guard:flags['writer_tail_guard_trial_candidate']=True
 candidate=build_rom(profile_source(FONT,True),**flags)
 raw,_,l,r,_=candidate
 assert hashlib.sha256(raw).hexdigest()==('e140341e943bbd49e6b1f1a963d01f6385a9eddff5d09053d55da43827eb3a5d' if guard else '2344d3a9f7336629359df2a3afc5a891e76c27e0b19d88889f8c1fb4ec2bf60f')
 print('candidate',hashlib.sha256(raw).hexdigest(),r['common_linked_words'],r['page2_words'],r['page4_words'],flush=True)
 for code in (76,8,10):
  m,steps=lifecycle(candidate,code)
  assert m.fast==(['third'] if code==76 else []),'missing native accelerated draw or inappropriate reuse'
  if code==76:
   assert steps[2]<oldsteps[2]*0.5,(steps,oldsteps)
   print('PASS actual accelerated native tail, true retired counts baseline/candidate',oldsteps,steps,flush=True)
  else:print('PASS unsupported edit uses exact ordinary full renderer',code,steps,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--guard',action='store_true');run(p.parse_args().guard)

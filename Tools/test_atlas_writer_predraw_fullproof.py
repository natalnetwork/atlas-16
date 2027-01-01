#!/usr/bin/env python3
"""Actual synthetic PRE proof of current executable and full font, then pair."""
import hashlib
from test_atlas_writer_receipt_pair_live import Trace as PairTrace
from test_atlas_writer_storage_trial import Native,FONT,FLAGS,profile_source,build_rom,content,build_image,frame,import_font,AppMachine,GUI,frame_ddr,raster,expected_frame,Marker,MARKER
from atlas_native_writer_gate import RESULT
class Trap(Exception):pass
class Trace(PairTrace):
 def __init__(self,*args,badcode=False,badfont=False):
  super().__init__(*args);self.badcode=badcode;self.badfont=badfont;self.stage=None;self.code=set();self.font_reads=0;self.id_result=[];self.font_result=[];self.oldcode=None
  self.prooflabels={(self.labels[k][0],self.labels[k][1]):k for k in ('WR_PAIR_ID_OBSERVED','WR_PAIR_FONT_OBSERVED') if k in self.labels}
 def read(self,a):
  a&=32767
  if self.stage=='id' and 14752<=a<16232:self.code.add(a)
  if self.stage=='font' and 28672<=a<=32767 and self.bank==0x40d5+self.ram[3001]:self.font_reads+=1
  return super().read(a)
 def step_native(self):
  sig=(self.sel if self.pc>=24576 else None,self.pc)
  if self.pre.get(sig)=='WR_PAIR_QUERY_FIXTURE' and self.phase=='third':
   self.stage='id'
   if self.badcode:self.oldcode=self.ram[14752+512];self.ram[14752+512]^=1
   if self.badfont:self.synthetic[1200]^=1
  p=self.prooflabels.get(sig)
  if p=='WR_PAIR_ID_OBSERVED':
   self.id_result.append(self.ram[RESULT]);self.stage='font'
   assert self.ram[RESULT]==(0 if self.badcode else 1)
   if self.badcode:
    self.ram[14752+512]=self.oldcode;self.oldcode=None;self.pair_scope=None;self.scope=None;self.stage=None
   else:assert len(self.code)==1480
  if p=='WR_PAIR_FONT_OBSERVED':
   self.font_result.append(self.ram[5804]);self.stage=None
   assert self.ram[5804]==(4 if self.badfont else 0)
  if self.pc==self.labels['WRITER_GATE_STOP'][1] and self.badfont:
   assert self.bank==self.pair_old and not any(self.ram[5650:5853]) and not any(self.ram[6006:6011]) and self.ram[RESULT]==0
   raise Trap
  super().step_native()
def run():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True,writer_marker_code_candidate=True,writer_marker_live_candidate=True,writer_storage_trial_candidate=True,writer_storage_commit_trial_candidate=True,writer_pair_live_trial_candidate=True)
 flags['writer_predraw_fullproof_trial_candidate']=True
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags)
 assert hashlib.sha256(raw).hexdigest()=='425b664833cd3ebb0f8748d813cbfce4da73ae315ea77ddffc59343d386adfe4'
 assert (r['common_linked_words'],r['page2_words'],r['page6_words'])==(24562,6771,8124)
 print('candidate',hashlib.sha256(raw).hexdigest(),r['common_linked_words'],r['page2_words'],r['page6_words'],flush=True)
 f=import_font(FONT,size=14,codepoints=range(32,127));files=content(FONT);disk=build_image(files)
 for badcode,badfont in ((False,False),(True,False),(False,True)):
  m=Trace(raw,l,disk,f,badcode=badcode,badfont=badfont);m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0;m.phase='launch';m.click(390,300);m.until_app()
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
   except Trap:
    assert badfont and phase=='third' and m.id_result==[1] and m.font_result==[4] and not m.pairs
    assert not any(q[0]=='third' for q in m.stores)
    print('PASS pre-draw corrupted font cannot reach renderer/receipt writer',flush=True)
    break
   exact()
  if badfont:assert m.font_result==[4];continue
  assert m.id_result==[0 if badcode else 1],'missing pre-draw executable proof'
  assert m.font_result==([] if badcode else [0]) and m.font_reads==(0 if badcode else 2011)
  assert m.pairs==([] if badcode else [(0,(1,2))])
  marker=Marker.parse(m.ram[MARKER:MARKER+16]);assert marker.gens==((3,0) if badcode else (3,2))
  assert len([q for q in m.reads_trial if q[0]=='third'])==(4070 if badcode else 4198)
  assert len([q for q in m.stores if q[0]=='third'])==(2067 if badcode else 64)
  m.phase='close';m.close_app();assert frame(m)==expected_frame()[0]
  print('PASS actual pre-draw code/font/pair proof',badcode,len(m.code),m.font_reads,m.pairs,flush=True)
if __name__=='__main__':run()

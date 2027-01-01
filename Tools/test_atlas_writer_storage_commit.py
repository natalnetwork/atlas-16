#!/usr/bin/env python3
"""Native render proof -> synthetic capture -> marker commit; no physical grant."""
import hashlib,struct
from test_atlas_writer_storage_trial import Trace as Trial,Native,FONT,FLAGS,profile_source,build_rom,content,build_image,frame,import_font,AppMachine,GUI,TEXT,frame_ddr,raster,expected_frame,Marker,MARKER,STATUS,MAGIC,encode_font
class TrapReached(Exception):pass
class Trace(Trial):
 corrupt=False
 def step_native(self):
  if self.pc==self.labels['WRITER_GATE_STOP'][1] and self.pc<24576:
   assert self.corrupt and not any(self.ram[5540:5693]) and not any(self.ram[6001:6006]) and self.bank==self.oldbank
   raise TrapReached

  name=self.extra.get((self.sel if self.pc>=24576 else None,self.pc))
  if name=='WR_RENDER_FRAME_OBSERVED':
   assert self.scope is None
   if self.ram[STATUS]==0 and self.phase in ('first','second'):
    m=Marker.parse(self.ram[MARKER:MARKER+16]);assert m.pending==self.ram[13722]
    if self.approve and (not self.tamper or self.phase=='first'):
     self.ram[6001:6004]=[MAGIC,0xffff^MAGIC,m.owner];self.scope=m;self.oldbank=self.bank
     if self.corrupt and self.phase=='second':self.synthetic[1200]^=1
  if name=='WR_RENDER_FRAME_SCRUBBED' and self.scope is not None:
   assert self.bank==self.oldbank and not any(self.ram[5540:5693]) and not any(self.ram[6001:6006]);self.scope=None
  Native.step_native(self)
def run():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True,writer_marker_code_candidate=True,writer_marker_live_candidate=True,writer_storage_trial_candidate=True)
 flags['writer_storage_commit_trial_candidate']=True
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags)
 assert hashlib.sha256(raw).hexdigest()=='92f79f3c8c9e27a5cf93ee6519a615ac83eb146cd33a8f1eca87539408549deb'
 assert (r['common_linked_words'],r['page4_words'],r['page2_words'])==(24546,7924,5122)
 print('candidate',hashlib.sha256(raw).hexdigest(),r['common_linked_words'],r['page4_words'],r['page2_words'],flush=True)
 f=import_font(FONT,size=14,codepoints=range(32,127));font_words=list(struct.unpack('<2003H',encode_font(f)))
 files=content(FONT);disk=build_image(files)
 for approve,tamper,corrupt in ((False,False,False),(True,True,False),(True,False,False),(True,False,True)):
  m=Trace(raw,l,disk,f,approve=approve,tamper=tamper);m.corrupt=corrupt;m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0
  m.phase='launch';m.click(390,300);m.until_app();app=AppMachine(files['WRITER.ATX'],GUI,editor_services=True,editor_open=True)
  def exact(mode=GUI):
   assert frame_ddr(m,m.ram[2806])==app.frame
   if mode==GUI:assert frame(m)==raster(app.frame,f,view_pitch=14)
  def key(code,phase,mode=GUI):
   m.phase=phase;before=m.ram[24];m.keyboard=code;m.poll();m.keyboard=0
   for _ in range(25000):
    m.poll()
    if m.ram[24]!=before and m.ram[155]==14 and m.ram[2805]==mode and m.ram[2785]==1:break
   else:raise AssertionError('key timeout')
   exact(mode)
  exact()
  marker=Marker.parse(m.ram[MARKER:MARKER+16]);assert not any(marker.gens)
  for phase,k in [('first',65),('second',84)]:
   app.key(k)
   try:key(k,phase)
   except TrapReached:
    assert corrupt and phase=='second' and not any(q[0]=='second' for q in m.stores)
    marker=Marker.parse(m.ram[MARKER:MARKER+16]);assert marker.pending is not None and marker.gens[marker.pending]==0 and max(marker.gens)==1
    print('PASS corrupted font comparison fail-stop with no new receipt/write/valid generation',flush=True)
    break
   marker=Marker.parse(m.ram[MARKER:MARKER+16]);assert marker.pending is None
   if approve and (not tamper or phase=='first'):
    target=marker.front;tx=list(map(ord,app.frame.view.text));header=[21079,target,marker.owner,marker.epoch&65535,marker.epoch>>16,marker.generation&65535,marker.generation>>16,len(tx)]
    assert marker.gens[target]==marker.generation,'verified capture must commit matching generation'
    assert marker.gens[1-target]==(1 if phase=='second' else 0)
    assert m.synthetic[200:2203]==font_words and m.synthetic[target*8:target*8+8]==header
    assert m.synthetic[32+target*56:32+(target+1)*56]==tx+[0]*(56-len(tx))
    w=[q for q in m.stores if q[0]==phase];rd=[q for q in m.reads_trial if q[0]==phase]
    assert len(w)==(2067 if phase=='first' else 64),'warm compare should not rewrite font'
    assert len(rd)==(4070 if phase=='first' else 2067),'warm compare must read every font word'
    if phase=='second':assert marker.pair(marker.owner,marker.epoch,marker.font,target,trusted=True,drained=True,font_exact=True)==(1-target,1,target,2)
   else:assert not any(marker.gens) and not any(q[0]==phase for q in m.stores)
  if corrupt:
   assert phase=='second' and marker.pending is not None
   continue
  # Text mode invalidates both surface receipts; no new storage access.
  before=len(m.stores);app.switch(TEXT);key(141,'text',TEXT);assert not m.ram[MARKER+6] and not m.ram[MARKER+12]
  app.switch(GUI);key(141,'graphics');assert len(m.stores)==before and not m.ram[MARKER+6]
  m.phase='close';m.close_app();assert frame(m)==expected_frame()[0] and not any(m.ram[MARKER:MARKER+16])
  print('PASS synthetic receipt Commit/Compare actual native lifetime',approve,tamper,'writes',len(m.stores),'reads',len(m.reads_trial),flush=True)
if __name__=='__main__':run()

#!/usr/bin/env python3
"""Candidate phase-local receipt marker in inactive ATX2 graphics queue.

This is a native functional observation and test-only poison/restore, not
an allocated region, persistent receipt or actual hardware change.
"""
import argparse,collections,hashlib,struct,json
from pathlib import Path
from test_atlas_protected_direct_launch import Native,FONT,FLAGS,profile_source,build_rom
from test_atlas_writer_render_frame import CANDIDATE_SHA
from package_atlas_native_boot_disk import content
from test_atlas_protected_app_errors import build_image,frame,import_font
from test_atx3_banked import frame_ddr
from test_atx3_gui_render import raster
from test_atx3_text_render import expected as text_expected
from test_atlas_protected_terminal_modal import expected_frame
from atlas_app import AppMachine,GUI,TEXT
from atlas_atx3_gui_font import encode_font
LO,HI=13800,13815
INVALIDATE=('DOS_OWNER_REVOKE','GFX_NATIVE_INIT','SHELL_INIT','ATX_RUN','SHELL_BASIC','SHELL_APP_RESTORE','SHELL_APP_ERROR','FS_HEADER_BEGIN','SHELL_APP_BEGIN','ATX3_FONT_LOAD','SHELL_APP_TEXT_SELECT','SHELL_APP_EXIT_SELECT','SHELL_APP_QUARANTINE','GFX_NATIVE_EXECUTE','GFX_DESKTOP_DRAW','SETUP_LOAD','FAIL','WRITER_FONT_POLL','DOS_OWNER_STOP','DOS_OWNER_AFTER_ERROR')
class Trace(Native):
 def __init__(self,img,l,disk,font,poison):
  super().__init__(img,l,disk,font);self.watch={(l[k][0],l[k][1]):k for k in ('WR_RENDER_ID_RESUME',*INVALIDATE)}
  self.phase='cold';self.poison=poison;self.marker_live=False;self.saved=None;self.marker_events=[];self.accesses=collections.Counter()
 def read(self,a):
  a&=32767
  if LO<=a<=HI:
   self.accesses[(self.phase,'read')]+=1
   assert not self.marker_live,('receipt marker read by old path',self.phase,a,self.pc)
  return super().read(a)
 def write(self,a,v):
  a&=32767
  if LO<=a<=HI:
   self.accesses[(self.phase,'write')]+=1
   assert not self.marker_live,('receipt marker write by old path',self.phase,a,self.pc)
  super().write(a,v)
 def step_native(self):
  name=self.watch.get((self.sel if self.pc>=24576 else None,self.pc))
  if name in INVALIDATE and self.marker_live:
   if self.poison:
    assert self.ram[LO:HI+1]==[0xb000+i for i in range(HI-LO+1)]
    self.ram[LO:HI+1]=self.saved
   self.marker_live=False;self.marker_events.append(dict(phase=self.phase,action='invalidate',hook=name,owner=self.ram[3610]))
  if name=='WR_RENDER_ID_RESUME' and self.d==1 and self.ram[14109]==2:
   flags=self.ram[13960:13964];assert flags[0]==flags[1]==flags[3]==0,('active graphics batch',self.phase,flags)
   if not self.marker_live:
    self.marker_live=True;self.saved=self.ram[LO:HI+1].copy()
    if self.poison:self.ram[LO:HI+1]=[0xb000+i for i in range(HI-LO+1)]
    self.marker_events.append(dict(phase=self.phase,action='admit-observation',hook=name,owner=self.ram[3610],queue_flags=flags))
  super().step_native()
def run():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True)
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags);assert hashlib.sha256(raw).hexdigest()==CANDIDATE_SHA
 fonts=[import_font(FONT.with_name(n),size=14,codepoints=range(32,127)) for n in ('FreeSans.ttf','FreeMono.ttf','FreeSerif.ttf')];blobs=[encode_font(f) for f in fonts]
 files=content(FONT);files.update({'MONO.FNT':blobs[1],'SERIF.FNT':blobs[2]});disk=build_image(files);disk_sha=hashlib.sha256(disk).hexdigest();assert disk_sha=='5485caf62269d749f19e24701006c2441a07f4416432103641ae0736897d0190';report=[]
 for poison in (False,True):
  m=Trace(raw,l,disk,fonts[0],poison);m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0;m.phase='launch';m.click(390,300);m.until_app()
  app=AppMachine(files['WRITER.ATX'],GUI,editor_services=True,editor_open=True);active=0;seq=4
  def exact():
   assert frame_ddr(m,m.ram[2806])==app.frame and m.ram[14109]==2 and m.ram[3610]!=0
   if app.frame.mode==GUI:assert frame(m)==raster(app.frame,fonts[active],view_pitch=14)
   else:assert m.text_front==text_expected(app.frame)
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
   else:raise AssertionError(('font switch timeout',phase,m.ram[3001],m.ram[14460],m.ram[155]))
   active=i;assert len(m.requests)>oldrequests
   assert struct.pack('<2003H',*m.fonts[213+m.ram[3001]][:2003])==blobs[i]
   exact();print('PASS actual Writer font button',phase,'sectors',len(m.requests)-oldrequests,flush=True)
  exact();app.key(65);key(65,'first-edit',GUI);app.key(84);key(84,'warm-edit',GUI)
  choose(1,370,'font-mono');choose(2,450,'font-serif');choose(0,300,'font-sans')
  app.switch(TEXT);key(141,'f1-text',TEXT);assert not m.marker_live
  app.switch(GUI);key(141,'f1-graphics',GUI)
  m.phase='close';m.close_app();assert not m.marker_live and frame(m)==expected_frame()[0],(m.marker_live,hashlib.sha256(frame(m)).hexdigest(),hashlib.sha256(expected_frame()[0]).hexdigest(),m.marker_events)
  report.append(dict(events=m.marker_events,accesses={str(k):v for k,v in m.accesses.items()},reads_total=len(m.requests)))
 assert report[0]==report[1],(report[0],report[1])
 result=dict(rom_sha256=CANDIDATE_SHA,disk_sha256=disk_sha,candidate=[LO,HI],ordinary_and_poison_match=True,observations=report[0],allocated=False)
 print('QUEUE_AUDIT',json.dumps(result,sort_keys=True),flush=True);return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',type=Path);a=p.parse_args();r=run()
 if a.check:assert json.loads(a.check.read_text())==r;print('PASS pinned queue lifecycle and actual font resources',flush=True)

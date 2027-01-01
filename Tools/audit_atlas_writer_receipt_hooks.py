#!/usr/bin/env python3
"""Read-only hook inventory and native functional lifecycle trace for Writer receipts.

No instruction patch, RAM allocation, physical grant or trust pin update.
"""
import argparse,collections,hashlib,json
from pathlib import Path
import atlas_dos_native_check as native
from test_atlas_protected_app_errors import Native,FONT,FLAGS,profile_source,frame,import_font,build_image
from package_atlas_native_boot_disk import content,GUI_PIN
from atlas_app import AppMachine,GUI,TEXT
from test_atx3_banked import frame_ddr
from test_atx3_gui_render import raster
from test_atx3_text_render import expected as text_expected
from test_atlas_protected_terminal_modal import expected_frame
HOOKS=('GFX_NATIVE_INIT','SHELL_INIT','SHELL_APP_BEGIN','ATX3_FONT_LOAD','SHELL_APP_TEXT_SELECT','SHELL_APP_EXIT_SELECT','SHELL_APP_QUARANTINE','GFX_NATIVE_EXECUTE','GFX_NATIVE_FILL','GFX_NATIVE_GLYPH','GFX_DESKTOP_DRAW','SETUP_LOAD','FAIL','SHELL_APP_EVENT','SHELL_APP_GUI_DRAW','SHELL_APP_GUI_PRESENTED','SHELL_APP_GUI_OK','WRITER_FONT_POLL','WRITER_FONT_RETURN','DOS_OWNER_STOP','DOS_OWNER_AFTER_ERROR','SHELL_DESKTOP')
class Trace(Native):
 def __init__(self,img,l,disk,font):
  super().__init__(img,l,disk,font);self.watch={(l[k][0],l[k][1]):k for k in HOOKS};assert len(self.watch)==len(HOOKS)
  self.count=collections.Counter();self.exec_scope=collections.Counter();self.phase='cold';self.presented=[];self.last_ok=0
 def step_native(self):
  name=self.watch.get((self.sel if self.pc>=24576 else None,self.pc))
  if name:
   self.count[(self.phase,name)]+=1
   if name in ('GFX_NATIVE_EXECUTE','GFX_NATIVE_FILL','GFX_NATIVE_GLYPH'):self.exec_scope[(self.phase,name,self.ram[9905],self.ram[14109])]+=1
   if name=='SHELL_APP_GUI_PRESENTED':
    if self.ram[13746]==0:self.last_ok+=1
   if name=='SHELL_APP_GUI_OK':
    assert self.ram[13746]==0 and self.last_ok==len(self.presented)+1 and self.ram[14109]==2 and self.ram[3610]!=0 and self.ram[9905]==2 and self.mode
    self.presented.append(dict(phase=self.phase,front=self.ram[13722],owner=self.ram[3610],bank=self.bank,status=self.ram[13746]))
  super().step_native()

def run(expected_pin=GUI_PIN,expected_common=23746):
 raw,_,l,r,_=native.build(profile_source(FONT,True),**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True)
 assert hashlib.sha256(raw).hexdigest()==expected_pin and r['common_linked_words']==expected_common
 font=import_font(FONT,size=14,codepoints=range(32,127));files=content(FONT);disk=build_image(files);m=Trace(raw,l,disk,font)
 m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0;m.phase='launch';m.click(390,300);m.until_app();app=AppMachine(files['WRITER.ATX'],GUI,editor_services=True,editor_open=True)
 def exact(mode):
  assert frame_ddr(m,m.ram[2806])==app.frame and m.ram[14109]==2 and m.ram[3610]!=0
  if mode==GUI:assert frame(m)==raster(app.frame,font,view_pitch=14)
  else:assert m.text_front==text_expected(app.frame)
 exact(GUI)
 def key(code,mode,phase):
  m.phase=phase;before=m.ram[24];m.keyboard=code;m.poll();m.keyboard=0
  for _ in range(25000):
   m.poll()
   if m.ram[24]!=before and m.ram[155]==14 and m.ram[2805]==mode and m.mode==(mode==GUI) and m.ram[2785]==1:break
  else:raise AssertionError(('interactive event did not finish',code,mode))
  exact(mode)
 app.key(65);key(65,GUI,'first-edit');app.key(84);key(84,GUI,'warm-edit');app.switch(TEXT);key(141,TEXT,'f1-text');app.switch(GUI);key(141,GUI,'f1-graphics')
 m.phase='close';m.close_app();assert frame(m)==expected_frame()[0] and m.ram[3610]==0
 assert [x['phase'] for x in m.presented]==['launch','first-edit','warm-edit','f1-graphics'],m.presented
 assert all(m.count[(p,'SHELL_APP_GUI_DRAW')]==1 for p in ('launch','first-edit','warm-edit','f1-graphics'))
 assert m.count[('launch','ATX3_FONT_LOAD')] and m.count[('f1-text','SHELL_APP_TEXT_SELECT')] and m.count[('close','SHELL_APP_EXIT_SELECT')]
 # The actual renderer uses lower FILL/GLYPH entry points. The earlier
 # generic GFX_NATIVE_EXECUTE hook is not observed for these Writer
 # lifecycles; blindly invalidating at all low-level writes would discard
 # the front receipt during normal authorized back-surface rendering.
 assert all(m.exec_scope[(p,k,2,2)]>0 for p in ('launch','first-edit','warm-edit','f1-graphics') for k in ('GFX_NATIVE_FILL','GFX_NATIVE_GLYPH')),m.exec_scope
 assert all(m.exec_scope[(p,'GFX_NATIVE_EXECUTE',2,2)]==0 for p in ('launch','first-edit','warm-edit','f1-graphics')),m.exec_scope
 report=dict(rom_sha256=expected_pin,hook_locations={k:l[k] for k in HOOKS},common_free=24576-r['common_linked_words'],page4_free=8192-r['page4_words'],presented=m.presented,observed_hook_counts={p:{k:v for (q,k),v in m.count.items() if q==p} for p in ('cold','launch','first-edit','warm-edit','f1-text','f1-graphics','close')},writer_graphics_entries={p:{k:m.exec_scope[(p,k,2,2)] for k in ('GFX_NATIVE_EXECUTE','GFX_NATIVE_FILL','GFX_NATIVE_GLYPH')} for p in ('launch','first-edit','warm-edit','f1-graphics')},native_receipt_storage=False)
 print(json.dumps(report,indent=2));print('PASS exact observed Writer hook lifecycle, low-level graphics invalidation requires scoped exclusion; no receipt mutation');return report
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',type=Path);a=p.parse_args();report=run()
 if a.check:assert json.loads(a.check.read_text())==report;print('PASS pinned hook inventory and observed trace')

#!/usr/bin/env python3
"""Direct native GUI app retains one state across deliberate F1 frontend switches."""
from test_atlas_protected_app_errors import Native,FONT,FLAGS,profile_source,build_rom,editor_image,encode_font,import_font,frame
from atlas_app import AppMachine,GUI,TEXT
from atlasfs import build_image
from test_atx3_banked import frame_ddr
from test_atx3_gui_render import raster
from test_atx3_text_render import expected as text_expected
from test_atlas_protected_terminal_modal import expected_frame

def run():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True)
 raw,_,l,_,_=build_rom(profile_source(FONT,True),**flags)
 font=import_font(FONT,size=14,codepoints=range(32,127));image=editor_image()
 for close_in_text in (True,False):
  m=Native(raw,l,build_image({'EDIT.ATX':image,'ATLAS.FNT':encode_font(font)}),font);m.desktop();m.click(260,300);m.until_app()
  app=AppMachine(image,GUI);assert frame_ddr(m,m.ram[2806])==app.frame and frame(m)==raster(app.frame,font)
  def key(code,mode):
   before=m.ram[24];m.keyboard=code;m.poll();m.keyboard=0
   for n in range(25000):
    m.poll()
    if m.ram[24]!=before and m.ram[155]==14 and m.ram[2805]==mode and m.mode==(mode==GUI) and m.ram[2785]==1:break
   else:raise AssertionError(('interactive event did not finish',code,mode,m.ram[155],m.ram[188],m.mode,m.ram[2805]))
   assert frame_ddr(m,m.ram[2806])==app.frame and m.ram[14109]==1 and m.ram[3610]!=0
   if mode==GUI:assert frame(m)==raster(app.frame,font)
   else:assert m.text_front==text_expected(app.frame)
  app.key(ord('A'));key(ord('A'),GUI)
  app.switch(TEXT);key(141,TEXT)
  app.key(ord('B'));key(ord('B'),TEXT)
  assert app.frame.view.text=='AB' and m.mode_requests.count(0)==1
  if not close_in_text:
   app.switch(GUI);key(141,GUI);assert app.frame.view.text=='AB'
  m.close_app();assert frame(m)==expected_frame()[0] and m.mode_requests.count(0)==1
  print('PASS direct native Editor F1 shared AB, explicit TEXT only, desktop restore',close_in_text,m.mode_requests,flush=True)
if __name__=='__main__':run()

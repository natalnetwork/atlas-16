#!/usr/bin/env python3
"""Deterministic native instruction/work counters, not a physical speed claim."""
import json,hashlib
from test_atlas_protected_direct_launch import Native,FONT,FLAGS,profile_source,build_rom,editor_image,encode_font,import_font,writer_image,compile_app,Path
from atlasfs import build_image
from atlas_app import AppMachine,GUI
from test_atlas_protected_app_errors import frame
from test_atlas_protected_terminal_modal import expected_frame
from test_atx3_gui_render import raster
from test_atx3_banked import frame_ddr

def run():
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True)
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags)
 font=import_font(FONT,size=14,codepoints=range(32,127));fontblob=encode_font(font)
 calc=compile_app((Path(__file__).resolve().parents[1]/'Software/sdk/CALC.BAS').read_text())
 rows=[]
 def sample(m):return dict(instructions=m.steps,blit_commands=m.starts,sector_words=m.hal_words,graphics_mode_requests=m.mode_requests.count(1))
 def delta(a,b):return {k:b[k]-v for k,v in a.items()}
 for name,image,x,writer in (('EDIT.ATX',editor_image(),260,False),('WRITER.ATX',writer_image(),390,True),('CALC.ATX',calc,500,False)):
  for cold in (False,True):
   m=Native(raw,l,build_image({name:image,'ATLAS.FNT':fontblob}),font);m.desktop()
   if cold:m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0
   start=sample(m);m.click(x,300);m.until_app();launch=delta(start,sample(m))
   app=AppMachine(image,GUI,editor_services=writer,editor_open=writer)
   assert frame_ddr(m,m.ram[2806])==app.frame and frame(m)==raster(app.frame,font,view_pitch=14 if writer else 16)
   event=None
   if name in ('EDIT.ATX','WRITER.ATX'):
    start=sample(m);m.keyboard=65;m.poll();m.keyboard=0
    for n in range(25000):
     m.poll()
     if m.ram[155]==14 and m.ram[2785]==1:break
    else:raise AssertionError('editor key timeout')
    app.key(65);assert frame_ddr(m,m.ram[2806])==app.frame and frame(m)==raster(app.frame,font,view_pitch=14 if writer else 16)
    event=delta(start,sample(m))
   start=sample(m);m.close_app();close=delta(start,sample(m))
   assert frame(m)==expected_frame()[0] and 0 not in m.mode_requests
   rows.append(dict(app=name,cold=cold,launch=launch,character_key=event,close=close))
 print(json.dumps(dict(profile='functional native CPU model; storage/graphics latency abstracted',rom_sha256=hashlib.sha256(raw).hexdigest(),common_rom_words=r['common_linked_words'],page7_words=r['page7_words'],measurements=rows),indent=2))
if __name__=='__main__':run()

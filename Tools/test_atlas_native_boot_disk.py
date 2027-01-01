#!/usr/bin/env python3
"""Single shared read-only SDK image: native CPU app launch/close regression."""
import hashlib,json,tempfile,zipfile
from pathlib import Path
from package_atlas_native_boot_disk import build,content,GUI_PIN
from test_atlas_protected_app_errors import Native,FONT,FLAGS,profile_source,build_rom,frame,import_font
from test_atlas_protected_terminal_modal import expected_frame
from test_atx3_gui_render import raster
from test_atx3_banked import frame_ddr
from atlas_app import AppMachine,GUI
from atlasfs import parse_image

def run():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);a,b=d/'a.zip',d/'b.zip';disk,m=build(FONT,a);build(FONT,b);assert a.read_bytes()==b.read_bytes()
  with zipfile.ZipFile(a) as z:assert z.read('ATLAS16-BOOT.IMG')==disk and json.loads(z.read('MANIFEST.json'))==m
  assert hashlib.sha256(disk).hexdigest()==m['sha256'] and not m['physical_access_allowed'] and not m['bootable_sd']
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True)
 raw,_,l,_,_=build_rom(profile_source(FONT,True),**flags);assert hashlib.sha256(raw).hexdigest()==GUI_PIN
 font=import_font(FONT,size=14,codepoints=range(32,127));files=content(FONT);entries={e.name:e for e in parse_image(disk).entries}
 for origin,(name,x,writer) in enumerate((('EDIT.ATX',260,False),('WRITER.ATX',390,True),('CALC.ATX',500,False)),1):
  cpu=Native(raw,l,disk,font);cpu.desktop();cpu.ram[189]=0;cpu.ram[44]=0;cpu.ram[45:50]=[0]*5;cpu.ram[3000]=0
  cpu.click(x,300);cpu.until_app();expected=AppMachine(files[name],GUI,editor_services=writer,editor_open=writer)
  assert cpu.ram[14109]==origin and frame_ddr(cpu,cpu.ram[2806])==expected.frame and frame(cpu)==raster(expected.frame,font,view_pitch=14 if writer else 16)
  for key in ('ATLAS.FNT',name):
   e=entries[key];assert set(range(e.first_lba,e.first_lba+e.sectors))<=set(cpu.requests)
  assert cpu.requests[0]==0 and 0 not in cpu.mode_requests
  cpu.close_app();assert frame(cpu)==expected_frame()[0]
  print('PASS shared cold boot-disk',name,'native reads',len(cpu.requests),'sector words',cpu.hal_words,flush=True)
if __name__=='__main__':run()

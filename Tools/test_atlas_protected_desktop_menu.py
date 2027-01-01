#!/usr/bin/env python3
"""Exact protected Document ROM: deliberate Text mode hit, no Escape/X exit.

Functional native CPU execution only. This does not qualify remaining app
launches, modal drawing, the hardware image pin or board programming.
"""
import argparse,hashlib,struct
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import CPU,OPTS
from test_atlas_graphics_execute import A,B,SPAN

FONT=Path(__file__).resolve().parents[2]/'toolchain/fonts-bookworm/usr/share/fonts/truetype/freefont/FreeSans.ttf'
FLAGS=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,
 file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,
 file_app_stream_candidate=True,file_app_status_candidate=True,writer_identity_candidate=True,
 writer_capture_candidate=True,writer_wire_candidate=True)

def candidate(old=False):
 source=profile_source(FONT,True)
 raw,_,labels,report,_=build_rom(source,**FLAGS,**({} if old else {'protected_desktop_menu_font':FONT}))
 return raw,labels,report

def test(raw,labels,report):
 def open_desktop():
  m=CPU(labels,2)
  assert m.desktop(raw)=='SHELL_START_OUTPUT' and m.ram[188]==47
  assert m.mode and m.ram[14051]==m.ram[14084]==1
  assert m.mode_requests==[1]
  assert len(m.writes)==SPAN
  m.ram[155]=1;m.ram[146]=0;m.ram[147]=2;m.ram[157]=0;m.ram[156]=m.ram[24]
  return m
 def poll(m,x,y,b,meta=0xc001):
  m.sample=(x,y,b,meta)
  assert m.advance(raw,'SHELL_STEP',('KEY_POLL',),10000)=='KEY_POLL'
 def click(m,x,y):
  poll(m,x,y,0x8000);poll(m,x,y,0x8001);poll(m,x,y,0x8000)
 m=open_desktop()
 m.ram[24]+=1;m.ram[25]=140
 poll(m,427,240,0x8000)
 assert m.mode_requests==[1] and m.mode and m.ram[14051]==1,'Escape incorrectly exits protected Desktop'
 # Repeat and release on a former window close region, now inert.
 click(m,600,95)
 assert m.mode_requests==[1] and m.mode,'former X incorrectly exits protected Desktop'
 # Terminal/System menu and terminal icon have no implementation in this
 # *experiment*. Prevent their old text fallback; real modal is next.
 for x,y in ((262,10),(59,155)):
  click(m,x,y);assert m.mode_requests==[1] and m.mode,'unsupported terminal fell into text mode'
 # Half-open geometry and held button/drag cancellation.
 for x,y in ((343,10),(454,10),(356,26)):
  click(m,x,y);assert m.mode_requests==[1] and m.mode
 poll(m,356,10,0x8001);poll(m,470,10,0x8001);poll(m,356,10,0x8000)
 assert m.mode_requests==[1] and m.mode,'drag-out must cancel'
 click(m,356,10)
 assert m.mode_requests==[1,0] and m.ram[155]==10,'deliberate Text mode click must request text mode'
 assert m.advance(raw,'SHELL_MODE_WAIT',('SHELL_START_OUTPUT',),10000)=='SHELL_START_OUTPUT'
 assert not m.mode and m.ram[14051]==m.ram[14084]==0 and m.ram[188]==40
 assert report['common_linked_words']<=24576 and all(report[f'page{i}_words']<=8192 for i in range(8))
 # Independently render the intended visual scene, including real removed
 # X and new menu label, then compare every logical pixel from native
 # executed draw commands. This is not a physical/RTL frame.
 from atlas_desktop_demo import scene,render
 from atlas_graphics_font import import_font
 expected=render(scene(import_font(FONT),escape=True,launcher=True,direct_menu=True))
 surface=A
 actual=bytes(v for i in range(SPAN) for v in (m.writes[surface+i]>>8,m.writes[surface+i]&255))
 assert actual==expected,'native menu scene does not match intended visual geometry'
 # Every previously guarded field must still deny entry to the shared
 # app/document staging area. Poison the entire staging range.
 from atlas_dos_scene_bank import IDLE,SCRATCH
 for addr in dict.fromkeys(IDLE+SCRATCH):
  q=CPU(labels,3);q.ram[addr]=1;q.ram[14048]=labels['GFX_DESKTOP_DREW'][1]
  q.ram[4096:6144]=[0xface]*2048
  assert q.advance(raw,'GFX_DEMO_DRAW',('GFX_DESKTOP_DREW','DOS2T_SCENE_TRAP','DOS2W_TRAP')) in ('GFX_DESKTOP_DREW','DOS2W_TRAP')
  assert q.ram[4096:6144]==[0xface]*2048 and not q.selector_writes and q.ram[addr]==1
 print('PASS protected scene pixel equality',len(actual),'and guarded staging fields',len(set(IDLE+SCRATCH)),flush=True)
 # Prior protected Writer execution and state must be identical.
 old,oldlabels,_=candidate(True)
 assert hashlib.sha256(old).hexdigest()=='e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7'
 from test_atlas_native_writer_gate import harness
 from test_atlas_native_document_lease import edit
 from atlas_native_writer_identity import expected_image
 x=harness(expected_image(),struct.unpack('<90112H',old),oldlabels)
 y=harness(expected_image(),struct.unpack('<90112H',raw),labels)
 assert x.steps==y.steps
 for k in (65,66,8,10,67,68):
  assert edit(x,k)==edit(y,k) and x.banks==y.banks
 print('PASS six ordinary protected Writer key/render pairs unchanged, exact retirement counts and bank state',flush=True)
 print('PASS protected native explicit-menu subset, Escape/X/two terminal regions/three boundaries/drag denied, confirmed Text mode',hashlib.sha256(raw).hexdigest(),report['common_linked_words'],flush=True)
 return m

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--old',action='store_true');a=p.parse_args()
 test(*candidate(a.old))

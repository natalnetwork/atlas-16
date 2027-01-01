#!/usr/bin/env python3
"""Actual linked protected Terminal unavailable modal, functional CPU model."""
import argparse,hashlib
from test_atlas_protected_desktop_menu import FONT,FLAGS
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import CPU
from atlas_desktop_demo import Rect,GlyphDraw,scene,render
from atlas_graphics_font import import_font
from test_atlas_graphics_execute import A,B,SPAN

def expected_frame():
 font=import_font(FONT)
 normal=scene(font,escape=True,launcher=True,direct_menu=True)
 modal=[Rect(248,168,364,151,73),Rect(242,162,364,151,0),
        Rect(244,164,360,147,219),Rect(244,164,360,24,10),
        Rect(367,260,120,35,0),Rect(369,262,116,31,182)]
 for x,y,string,color in ((254,182,'AtlasOS',255),(270,218,'Terminal',0),
                        (270,242,'Not available yet.',0),(417,282,'OK',0)):
  for ch in string:
   g=font.glyphs[ord(ch)]
   if any(g.rows):modal.append(GlyphDraw(x+g.left,y+g.top,g.width,g.height,color,g.rows))
   x+=g.advance
 return render(normal),render(normal+modal)

def test(old=False,banked=False):
 source=profile_source(FONT,True)
 raw,_,labels,report,_=build_rom(source,**FLAGS,protected_desktop_menu_font=FONT,**({} if old else {'protected_terminal_modal':True,'protected_gui_banked':banked}))
 normal,alert=expected_frame()
 def frame(m):
  surf=A if m.front==0 else B
  return bytes(v for i in range(SPAN) for v in (m.writes[surf+i]>>8,m.writes[surf+i]&255))
 def open_desktop():
  m=CPU(labels,2);assert m.desktop(raw)=='SHELL_START_OUTPUT' and m.ram[188]==47
  assert m.mode and m.ram[14051]==m.ram[14084]==1 and frame(m)==normal
  m.ram[155]=1;m.ram[146]=0;m.ram[147]=2;m.ram[157]=0;m.ram[156]=m.ram[24]
  return m
 def poll(m,x,y,b):
  m.sample=(x,y,b,0xc001)
  # A modal redraw uses the real desktop renderer and may return via
  # its hidden console response, then restarts the interactive loop.
  stop=m.advance(raw,'SHELL_STEP',('KEY_POLL','SHELL_START_OUTPUT'),4_000_000)
  if stop=='SHELL_START_OUTPUT':
   m.ram[155]=1;m.ram[146]=0;m.ram[147]=2;m.ram[157]=0;m.ram[156]=m.ram[24]
  assert m.mode and 0 not in m.mode_requests,'modal fell out of graphics'
 def click(m,x,y):
  poll(m,x,y,0x8000);poll(m,x,y,0x8001);poll(m,x,y,0x8000)
 for x,y in ((262,10),(59,155)):
  m=open_desktop()
  before=m.front;click(m,x,y)
  assert m.front!=before and frame(m)==alert,'Terminal must produce native graphical message, not an inert action'
  assert m.ram[14104]==2
  # Clicking the underlying menu/editor does nothing while modal.
  before=m.front;click(m,356,10);click(m,260,300)
  assert m.front==before and m.ram[14104]==2 and frame(m)==alert
  # Drag out of OK must not resolve the modal.
  poll(m,420,275,0x8001);poll(m,630,275,0x8001);poll(m,420,275,0x8000)
  assert m.ram[14104]==2 and m.front==before
  if x==262:click(m,420,275)
  else:
   m.ram[24]+=1;m.ram[25]=140;poll(m,590,200,0x8000)
  assert m.ram[14104]==0 and frame(m)==normal and m.front!=before
  print('PASS native Terminal modal opened, underlying actions suppressed, closed, restored',x,y,flush=True)
 # Check the reused exclusive staging guard on each original field,
 # including malformed modal phase. No mutation of live document data.
 from atlas_dos_scene_bank import IDLE,SCRATCH
 for addr in dict.fromkeys(IDLE+SCRATCH):
  q=CPU(labels,3);q.ram[addr]=1;q.ram[14048]=labels['GFX_DESKTOP_DREW'][1];q.ram[14104]=1
  q.ram[4096:6144]=[0xface]*2048
  assert q.advance(raw,'GFX_DEMO_DRAW',('GFX_DESKTOP_DREW','DOS2T_SCENE_TRAP','DOS2W_TRAP')) in ('GFX_DESKTOP_DREW','DOS2W_TRAP')
  assert q.ram[4096:6144]==[0xface]*2048 and not q.selector_writes and q.ram[addr]==1
 for bad in (2,3,65535):
  q=CPU(labels,3);q.ram[14104]=bad;q.ram[14048]=labels['GFX_DESKTOP_DREW'][1];q.ram[4096:6144]=[0xface]*2048
  assert q.advance(raw,'GFX_DEMO_DRAW',('GFX_DESKTOP_DREW','DOS2T_SCENE_TRAP'))=='DOS2T_SCENE_TRAP'
  assert q.ram[4096:6144]==[0xface]*2048,'malformed phase touched staging'
 # Measure exact normal DESKTOP path and ordinary Writer regression.
 from test_atlas_protected_desktop_menu import candidate
 oldraw,oldlabels,_=candidate()
 base=CPU(oldlabels,2);assert base.desktop(oldraw)=='SHELL_START_OUTPUT'
 new=CPU(labels,2);assert new.desktop(raw)=='SHELL_START_OUTPUT'
 assert base.writes==new.writes and new.retires>base.retires
 print('PASS normal scene exact frame, retirements',base.retires,new.retires,'delta',new.retires-base.retires,flush=True)
 from test_atlas_native_writer_gate import harness
 from test_atlas_native_document_lease import edit
 from atlas_native_writer_identity import expected_image
 import struct
 x=harness(expected_image(),struct.unpack('<90112H',oldraw),oldlabels)
 y=harness(expected_image(),struct.unpack('<90112H',raw),labels)
 assert x.steps==y.steps
 for k in (65,66,8,10,67,68):
  assert edit(x,k)==edit(y,k) and x.banks==y.banks
 print('PASS 45 original guards, 3 malformed phases, 6 protected Writer event pairs',flush=True)
 assert report['common_linked_words']<=24576 and all(report[f'page{i}_words']<=8192 for i in range(8))
 print('PASS modal candidate',hashlib.sha256(raw).hexdigest(),'common',report['common_linked_words'],'page7',report['page7_words'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--old',action='store_true');p.add_argument('--banked',action='store_true');a=p.parse_args();assert not (a.old and a.banked);test(a.old,a.banked)

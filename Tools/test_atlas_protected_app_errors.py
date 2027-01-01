#!/usr/bin/env python3
"""Native launch failure oracle: independent per-app message frame, no TEXT."""
import argparse
from test_atlas_protected_direct_launch import Native,FONT,FLAGS,profile_source,build_rom,editor_image,encode_font,import_font
from atlasfs import build_image
from atlas_desktop_demo import Rect,GlyphDraw,scene,render
from test_atlas_graphics_execute import A,B,SPAN

NAMES=('Terminal','Files','Editor','Writer','Calc')
REASONS=('Not available yet.','Application not found.','Could not read or load.')

def expected(name,reason):
 font=import_font(FONT)
 normal=scene(font,escape=True,launcher=True,direct_menu=True)
 modal=[Rect(248,168,364,151,73),Rect(242,162,364,151,0),Rect(244,164,360,147,219),Rect(244,164,360,24,10),Rect(367,260,120,35,0),Rect(369,262,116,31,182)]
 for x,y,s,c in ((254,182,'AtlasOS',255),(270,218,name,0),(270,242,reason,0),(417,282,'OK',0)):
  for ch in s:
   g=font.glyphs[ord(ch)]
   if any(g.rows):modal.append(GlyphDraw(x+g.left,y+g.top,g.width,g.height,c,g.rows))
   x+=g.advance
 return render(normal),render(normal+modal)

def frame(m):
 base=A if m.front==0 else B
 return bytes(v for j in range(SPAN) for v in (m.writes[base+j]>>8,m.writes[base+j]&255))

def test(old=False):
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True)
 raw,_,l,r,_=build_rom(profile_source(FONT,True),**flags,**({} if old else {'protected_app_errors':True}))
 font=import_font(FONT,size=14,codepoints=range(32,127));fontblob=encode_font(font)
 # Missing app, wrong executable magic, bad verified file CRC, missing font,
 # unavailable app icons/menu. All are native file / pointer / error paths.
 good=editor_image()
 cases=[('Editor',2,260,300,{'ATLAS.FNT':fontblob},False,False),
        ('Writer',2,390,300,{'ATLAS.FNT':fontblob},False,False),
        ('Calc',2,500,300,{'ATLAS.FNT':fontblob},False,False),
        ('Editor',3,260,300,{'EDIT.ATX':b'NOPE'+good[4:],'ATLAS.FNT':fontblob},False,False),
        ('Editor',3,260,300,{'EDIT.ATX':good,'ATLAS.FNT':fontblob},True,False),
        ('Editor',3,260,300,{'EDIT.ATX':good},False,True),
        ('Editor',3,260,300,{'EDIT.ATX':good[:10]+b'\x00\x00'+good[12:],'ATLAS.FNT':fontblob},False,False),
        ('Editor',3,260,300,{'EDIT.ATX':good,'ATLAS.FNT':fontblob},'device',False),
        ('Editor',3,260,300,{'EDIT.ATX':good,'ATLAS.FNT':fontblob},'mount',False),
        ('Files',1,132,10,{'ATLAS.FNT':fontblob},False,False),
        ('Files',1,59,80,{'ATLAS.FNT':fontblob},False,False),
        ('Terminal',1,262,10,{'ATLAS.FNT':fontblob},False,False)]
 for name,why,x,y,files,corrupt,nofont in cases:
  disk=build_image(files)
  if corrupt is True:
   from atlasfs import parse_image
   e=next(e for e in parse_image(disk).entries if e.name=='EDIT.ATX');disk=bytearray(disk);disk[e.first_lba*512+76]^=1;disk=bytes(disk)
  m=Native(raw,l,disk,font);m.desktop()
  if corrupt=='device':
   from atlasfs import parse_image
   m.error_lba=next(e.first_lba for e in parse_image(disk).entries if e.name=='EDIT.ATX')
  if corrupt=='mount':
   m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.error_lba=0
  if nofont:m.ram[3000]=0
  m.click(x,y)
  for n in range(25000):
   if m.ram[14104]==2 and m.ram[14084]==1 and m.ram[155]==1:break
   m.poll()
   assert m.mode and 0 not in m.mode_requests,'error switched to TEXT'
   assert m.ram[155]!=14 or m.ram[2785]==0,"invalid application started"
  else:raise AssertionError(('native modal did not appear',name,why,m.ram[155],m.ram[188],m.ram[14109],m.requests))
  normal,modal=expected(name,REASONS[why-1]);assert frame(m)==modal,(name,why,'wrong popup pixels')
  assert (m.ram[14105],m.ram[14106])==(NAMES.index(name)+1,why)
  assert m.ram[3610]==0 and m.ram[2785]==0 and m.ram[14109]==0
  m.keyboard=140;m.poll();m.keyboard=0
  for n in range(25000):
   if m.ram[14104]==0 and m.ram[14084]==1 and m.ram[155]==1:break
   m.poll()
  else:raise AssertionError('close failed')
  assert frame(m)==normal and m.ram[14105]==m.ram[14106]==0 and 0 not in m.mode_requests
  print('PASS native app error',name,REASONS[why-1],m.requests,m.mode_requests,flush=True)
 # Deliberately corrupt modal metadata before the exclusive staging gate.
 from test_atlas_dos_scene_bank import CPU
 for phase,kind,reason in ((0,1,1),(0,0,1),(1,0,1),(1,6,1),(1,1,0),(1,1,4),(1,65535,1),(1,1,65535),(2,1,1),(1,1,2),(1,3,1)):
  q=CPU(l,3);q.ram[14104:14107]=[phase,kind,reason];q.ram[14048]=l['GFX_DESKTOP_DREW'][1];q.ram[4096:6144]=[0xface]*2048
  assert q.advance(raw,'GFX_DEMO_DRAW',('GFX_DESKTOP_DREW','DOS2T_SCENE_TRAP'))=='DOS2T_SCENE_TRAP',(phase,kind,reason)
  assert q.ram[4096:6144]==[0xface]*2048,'invalid popup touched live staging'
 print('PASS 11 malformed popup metadata cases leave staging intact',flush=True)
 print('ROM budget' ,r['common_linked_words'],r['page7_words'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--old',action='store_true');a=p.parse_args();test(a.old)

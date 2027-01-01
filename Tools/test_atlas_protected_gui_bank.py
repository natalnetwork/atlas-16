#!/usr/bin/env python3
"""Check page0 GUI renderer relocation against exact protected native ROM."""
import argparse,hashlib,struct
from test_atlas_protected_desktop_menu import FONT,FLAGS
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atx3_gui_render import GUIModel,pack,raster
from atlas_app import Frame,Label,Button,TextView,GUI
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font,BANKS,WORDS
from test_atx3_banked import FRAME_BANKS
from test_atlas_graphics_execute import A,B,SPAN

class CPU(GUIModel):
 def __init__(self,img,labels,font,sel=0):
  super().__init__();self.rom=struct.unpack('<90112H',img);self.labels=labels;self.sel=sel;self.switches=[];self.fail_restore=False
  self.irq=0;self.irq_mask=4
  b=struct.unpack(f'<{WORDS}H',encode_font(font))
  self.fonts[BANKS[0]][:WORDS]=b
  self.ram[3000]=1;self.ram[3001]=0;self.ram[3034]=b[6];self.ram[3035]=b[7]
  self.ram[155]=13;self.ram[3040]=labels['SHELL_APP_GUI_DRAWN'][1]
 def read(self,a):
  if a==25760:return self.sel
  if a==0x6470:return self.irq
  if a==0x6471:return self.irq_mask
  if a==0x647a:return self.labels['TIMER_ISR'][1]
  return super().read(a)
 def write(self,a,v):
  if a==25760:
   assert self.pc<24576 and 0<=v<8
   self.switches.append(v)
   if not (self.fail_restore and self.pc==self.labels.get('PGUI_RESTORE_WRITE',[None,-1])[1]):self.sel=v
   return
  super().write(a,v)
 def draw(self,frame,*,corrupt=None,limit=5_000_000):
  self.frames[FRAME_BANKS[self.ram[2806]]]=pack(frame)
  if corrupt:self.frames[FRAME_BANKS[self.ram[2806]]][corrupt[0]]=corrupt[1]
  self.pc=self.labels['ATX3_GUI_DRAW'][1]
  stops={self.labels[x][1]:x for x in ('SHELL_APP_GUI_DRAWN','PGUI_TRAP') if x in self.labels}
  for n in range(limit):
   if self.pc in stops:return stops[self.pc],n
   self.step(self.rom[self.pc+(8192*self.sel if self.pc>=24576 else 0)])
  raise AssertionError(('timeout',self.pc,self.sel))

def main(old=False):
 source=profile_source(FONT,True)
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True)
 predecessor,_,pl,pb,_=build_rom(source,**flags)
 raw,_,l,b,_=build_rom(source,**flags,**({} if old else {'protected_gui_banked':True}))
 assert b['common_linked_words']<=pb['common_linked_words']-1000,'no common ROM headroom recovered'
 assert l['PGUI_BODY'][0]==0 and l['AG_RECORD'][0] is None and l['EDITOR_LEX_VIEW'][0]==0
 font=import_font(FONT,size=14,codepoints=range(32,127))
 simple=Frame(GUI,(Label(30,40,'Atlas'),),(Button(70,80,100,35,1,'OK'),),None,None)
 complex=Frame(GUI,(Label(20,30,'Editor'),),(Button(10,10,60,30,1,'A'),),(40,90,120,100),TextView('A\nBC',2))
 for sel,frame in ((i,complex if i%2 else simple) for i in range(8)):
  x=CPU(predecessor,pl,font,sel);y=CPU(raw,l,font,sel)
  sx,n=x.draw(frame);sy,m=y.draw(frame)
  assert sx==sy=='SHELL_APP_GUI_DRAWN' and x.ram[3041]==y.ram[3041]==0
  assert x.writes==y.writes and x.frames==y.frames and x.bank==y.bank
  expected=raster(frame,font)
  assert bytes(v for i in range(SPAN) for v in (y.writes[A+i]>>8,y.writes[A+i]&255))==expected
  assert y.sel==sel and y.switches==[0,sel] and all(y.ram[i]==0 for i in range(3523,3527))
  assert 0<m-n<500
  print('PASS relocated actual GUI render',sel,n,m,'pixels',len(expected),flush=True)
 from atlas_dos_file_integration import F
 for addr,val in ((3523,1),(3524,1),(3525,1),(3526,1),(3040,123),(9926,1),(14104,2),(F.BANK_BUSY,1)):
  y=CPU(raw,l,font,3);y.ram[addr]=val
  assert y.draw(simple)[0]=='PGUI_TRAP' and not y.writes and not y.switches
 y=CPU(raw,l,font,3);y.fail_restore=True
 assert y.draw(simple)[0]=='PGUI_TRAP' and y.sel==0
 y=CPU(raw,l,font,7);assert y.draw(simple,corrupt=(0,33))[0]=='SHELL_APP_GUI_DRAWN' and y.ram[3041]==2 and not y.writes and y.sel==7
 y=CPU(raw,l,font,6);y.ram[20]=1
 assert y.draw(simple)[0]=='SHELL_APP_GUI_DRAWN' and y.ram[3041]==3 and not y.writes and not y.switches and y.sel==6
 y=CPU(raw,l,font,5);y.irq=1;y.irq_mask=1
 assert y.draw(simple)[0]=='PGUI_TRAP' and not y.writes and not y.switches
 y=CPU(raw,l,font,4);y.irq=1
 assert y.draw(simple)[0]=='SHELL_APP_GUI_DRAWN' and y.ram[3041]==0 and y.sel==4 and y.switches==[0,4]
 print('PASS eight invalid contexts, failed restore, invalid frame, classic unavailable, two IRQ cases; common',pb['common_linked_words'],b['common_linked_words'],'page0',b['page0_words'],'SHA',hashlib.sha256(raw).hexdigest(),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--old',action='store_true');a=p.parse_args();main(a.old)

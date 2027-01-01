#!/usr/bin/env python3
"""Actual protected ROM direct GUI launch and read-only native sector fixture.

No host GUI rendering, injected app frame or actual physical access. Sector
responses model the immutable AtlasFS disk; all parser, lookup, checksum,
loader, VM, rendering, owner and display-mode instructions execute natively.
"""
import argparse,hashlib,struct
from test_atlas_protected_desktop_menu import FONT,FLAGS
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atx3_gui_shell import Combined
from test_atx3_gui_render import raster
from test_atx3_banked import frame_ddr
from test_atlas_graphics_execute import A,B,SPAN
from test_atlas_dos_metadata import header
from atlasfs import build_image,parse_image
from atlas_app import AppMachine,GUI
from atlas_edit_app import editor_image
from atlas_native_writer_identity import expected_image as writer_image
from pathlib import Path
from test_atlas_basic_app import COUNTER,compile_app
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font,BANKS,WORDS

class Native(Combined):
 def __init__(self,img,l,disk,font):
  super().__init__();self.rom=struct.unpack('<90112H',img);self.labels=l;self.sel=2
  self.disk=disk;self.error_lba=None;self.dev=1;self.lba=0;self.idx=0;self.delay=0;self.requests=[];self.hal_words=0;self.mode_trace=[];self.steps=0
  self.ram[45:50]=header(disk);self.ram[44]=8;self.ram[31]=2;self.ram[3611]=7
  self.ram[189]=1
  f=struct.unpack(f'<{WORDS}H',encode_font(font))
  self.fonts[BANKS[0]][:WORDS]=f;self.ram[3000]=1;self.ram[3001]=0;self.ram[3034]=f[6];self.ram[3035]=f[7]
  self.irq=1;self.irq_mask=4
 def read(self,a):
  a&=32767
  if a==25760:return self.sel
  if a==0x6470:return self.irq
  if a==0x6471:return self.irq_mask
  if a==0x647a:return self.labels['TIMER_ISR'][1]
  if a==0x6481:
   if self.dev==3 and self.delay:
    self.delay-=1
    if self.delay==0:self.dev=13 if self.error_lba==self.lba else 21
   return self.dev
  if a==0x6485:
   assert self.dev==149 and 0<=self.idx<256
   self.hal_words+=1
   return struct.unpack_from('<H',self.disk,self.lba*512+self.idx*2)[0]
  if a==0x6486:return int(self.error_lba==self.lba)
  return super().read(a)
 def write(self,a,v):
  a&=32767;v&=65535
  if a==25760:assert self.pc<24576 and 0<=v<8;self.sel=v;return
  if a==0x6482:self.lba=v;return
  if a==0x6483:assert v==0;return
  if a==0x6480:
   if v==2:assert self.dev==1 and 0<=self.lba<len(self.disk)//512;self.requests.append(self.lba);self.dev=3;self.delay=3;return
   if v==0:assert self.dev in (13,21,149);self.dev=1;return
   if v==4:assert self.dev==3;self.dev=13;return
   raise AssertionError(('illegal read-only storage command',v))
  if a==0x6484:assert self.dev in (21,149) and v<256;self.idx=v;self.dev=149;return
  if a==0x6084:self.mode_trace.append((self.pc,v))
  super().write(a,v)
 def step_native(self):
  # Independent display/text ACK fixture completes at next guest poll.
  # Only actual native mode request may change the graphics flag.
  if not self.staging:self.text_ready=True
  self.step(self.rom[self.pc+(8192*self.sel if self.pc>=24576 else 0)])
  self.steps+=1
 def advance(self,entry,stops,limit=5_000_000):
  self.pc=self.labels[entry][1]
  addresses={self.labels[k][1]:k for k in stops}
  for n in range(limit):
   if self.pc in addresses:return addresses[self.pc]
   self.step_native()
  raise AssertionError(('timeout',entry,self.pc,self.sel,self.ram[155]))
 def desktop(self):
  self.ram[155]=1;self.ram[157]=7;self.ram[158]=0;self.ram[160:167]=list(map(ord,'desktop'))
  assert self.advance('SHELL_DISPATCH',('SHELL_START_OUTPUT','DOS_OWNER_STOP'))=='SHELL_START_OUTPUT'
  assert self.mode and self.ram[14051]==self.ram[14084]==1
  self.ram[155]=1;self.ram[146]=0;self.ram[147]=2;self.ram[157]=0;self.ram[156]=self.ram[24]
 def poll(self):
  # One real cooperative scheduler pass from keyboard through native HAL,
  # console, filesystem and shell. A long render is a bounded native pass.
  self.pc=self.labels['KEY_POLL'][1];self.step_native()
  for n in range(6_000_000):
   if self.pc==self.labels['KEY_POLL'][1]:return
   if self.pc in tuple(self.labels[k][1] for k in ('DOS_OWNER_STOP','DOS2R_LOADER_TRAP','PGUI_STOP','DOS2T_SCENE_TRAP','PD_LAUNCH_STOP') if k in self.labels):
    raise AssertionError(('native fail-stop',self.pc,self.sel,self.ram[155],self.ram[188]))
   self.step_native()
  raise AssertionError(('poll timeout',self.pc,self.sel,self.ram[155],self.ram[188]))
 def click(self,x,y):
  for seq,b in enumerate((0,1,0),1):
   self.sample=(x,y,0x8000|b,0xc000|seq);self.poll()
   assert 0 not in self.mode_requests,'desktop app click requested TEXT'
 def until_app(self):
  for i in range(25000):
   if self.ram[155]==14 and self.ram[2785]==1 and self.mode:return
   self.poll()
   assert 0 not in self.mode_requests,'direct launch requested TEXT while loading'
   if self.ram[155]==1 and self.ram[14104]==2:raise AssertionError(('launch produced error modal',self.ram[188],self.ram[14105:14110]))
  raise AssertionError(('direct launch did not reach interactive app',self.ram[155],self.ram[188],self.ram[44],self.dev,self.requests))
 def close_app(self):
  previous_text=self.mode_requests.count(0)
  self.keyboard=140;self.poll();self.keyboard=0
  for i in range(25000):
   self.poll()
   assert self.mode_requests.count(0)==previous_text,'closing direct GUI app requested TEXT'
   if self.ram[14051]==self.ram[14084]==1 and self.ram[14109]==0 and self.ram[155]==1 and self.mode:
    assert self.ram[2785]==0 and self.ram[3610]==0
    return
  raise AssertionError(('direct close did not restore Desktop',self.ram[155],self.ram[188],self.ram[14109]))


def test(old=False,errors=False):
 source=profile_source(FONT,True)
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True)
 raw,_,l,b,_=build_rom(source,**flags,**({} if old else {'protected_direct_launch':True,'protected_app_errors':errors}))
 font=import_font(FONT,size=14,codepoints=range(32,127))
 from test_atlas_protected_terminal_modal import expected_frame
 normal,_=expected_frame()
 calc=compile_app((Path(__file__).resolve().parents[1]/'Software/sdk/CALC.BAS').read_text())
 apps=(('EDIT.ATX',editor_image(),260,300),('WRITER.ATX',writer_image(),390,300),('CALC.ATX',calc,500,300))
 for i,(name,appfile,x,y) in enumerate(apps):
  disk=build_image({name:appfile,'ATLAS.FNT':encode_font(font)})
  m=Native(raw,l,disk,font);m.desktop()
  if i==2:
   m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0
  m.click(x,y);m.until_app()
  app=AppMachine(appfile,GUI,editor_services=(i==1),editor_open=(i==1))
  assert m.ram[2805]==GUI and frame_ddr(m,m.ram[2806])==app.frame
  base=A if m.front==0 else B;expected=raster(app.frame,font)
  assert bytes(v for j in range(SPAN) for v in (m.writes[base+j]>>8,m.writes[base+j]&255))==expected,name
  e=next(e for e in parse_image(disk).entries if e.name==name)
  assert all(j in m.requests for j in range(e.first_lba,e.first_lba+e.sectors)) and m.hal_words>=e.sectors*256
  if i==2:assert m.requests[0]==0 and m.ram[3000]==1
  m.close_app()
  base=A if m.front==0 else B
  assert bytes(v for j in range(SPAN) for v in (m.writes[base+j]>>8,m.writes[base+j]&255))==normal,name
  print('PASS direct native',name,'actual read-only sectors',m.requests,'HAL words',m.hal_words,'mode writes',m.mode_requests,flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--old',action='store_true');p.add_argument('--errors',action='store_true');a=p.parse_args();assert not(a.old and a.errors);test(a.old,a.errors)

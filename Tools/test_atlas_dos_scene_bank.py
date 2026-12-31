"""DOS2t: compare real prior shell scene, exact stage trace, complete frames."""
import argparse,hashlib,struct
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_desktop_pointer_shell import Model
from test_atlas_graphics_execute import A,B,SPAN
BASE='b4a6d30f0b0b215b65d70a9b97683ca2db750b4b11a7a49ae98754748e027994'
OPTS=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True,
 file_gate_candidate=True,file_crc_candidate=True,file_async_candidate=True,file_dispatch_candidate=True,
 file_loader_banked_candidate=True,file_app_stage_candidate=True)

def build_candidates(font,red=False,*,app_begin=False,app_dispatch=False):
 src=profile_source(font,True)
 old,_,ol,ob,_=build_rom(src,**OPTS);assert hashlib.sha256(old).hexdigest()==BASE
 if red:return (old,ol,ob),(old,ol,ob)
 raw,_,labels,budget,_=build_rom(src,**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=app_begin or app_dispatch,file_app_dispatch_candidate=app_dispatch)
 return (old,ol,ob),(raw,labels,budget)

class CPU(Model):
 def __init__(self,l,selector,**kw):
  super().__init__({k:v[1] for k,v in l.items()},**kw);self.labels=l;self.selector=selector
  self.selector_writes=[];self.stage=[];self.retires=0
 def read(self,a):
  if a==25760:return self.selector
  return super().read(a)
 def write(self,a,v):
  if a==25760:
   assert 0<=v<8;self.selector=v;self.selector_writes.append(v);return
  if 4096<=a<5436:self.stage.append((a,v&65535))
  return super().write(a,v)
 def advance(self,raw,start,stops,limit=4_000_000):
  rom=struct.unpack('<90112H',raw);self.pc=self.labels[start][1]
  stop={self.labels[k][1]:k for k in stops if k in self.labels}
  for _ in range(limit):
   if self.pc in stop:return stop[self.pc]
   self.step(rom[self.pc+(8192*self.selector if self.pc>=24576 else 0)]);self.retires+=1
  raise AssertionError(('timeout',start,self.pc))
 def desktop(self,raw):
  self.ram[155]=1;self.ram[157]=7;self.ram[158]=0;self.ram[160:167]=list(map(ord,'desktop'))
  return self.advance(raw,'SHELL_DISPATCH',('SHELL_START_OUTPUT','DOS2T_SCENE_TRAP','DOS_OWNER_STOP'))

def trace(old):
 raw,l,_=old;m=CPU(l,3);m.ram[14048]=l['GFX_DESKTOP_DREW'][1]
 assert m.advance(raw,'GFX_DEMO_DRAW',('GFX_RUN_NEXT',))=='GFX_RUN_NEXT'
 assert len(m.stage)==2483 and m.stage[:1340]==[(a,0) for a in range(4096,5436)] and m.ram[14097]==4096
 return m.stage,m.retires

def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--red',action='store_true');a=p.parse_args()
 old,new=build_candidates(a.font,a.red);raw,l,b=new;previous,cycles=trace(old)
 # Same exact data trace for all restored selectors, cold cost bounded.
 for sel in range(8):
  m=CPU(l,sel);m.ram[14048]=l['GFX_DESKTOP_DREW'][1]
  stop=m.advance(raw,'GFX_DEMO_DRAW',('GFX_RUN_NEXT','DOS2T_SCENE_TRAP'))
  assert stop=='GFX_RUN_NEXT' and m.stage==previous and m.selector==sel and m.selector_writes==[7,sel],('banked staging missing',sel,stop,m.selector_writes)
  assert cycles<m.retires<cycles+500 and all(m.ram[x]==0 for x in range(3523,3527))
  print('PASS stage selector',sel,'retires',m.retires,flush=True)
 assert old[2]['common_linked_words']-b['common_linked_words']>=2400,b
 # Full real native shell command, graphics front flip and cursor init,
 # independent prior instruction model; not a new browser/physical build.
 oldraw,ol,_=old;m0=CPU(ol,2);m1=CPU(l,2)
 for base in (A,B):
  assert m0.desktop(oldraw)=='SHELL_START_OUTPUT' and m1.desktop(raw)=='SHELL_START_OUTPUT'
  assert m0.ram[188]==m1.ram[188]==47 and m0.front==m1.front and m0.mode==m1.mode==True
  assert m0.writes==m1.writes and m0.tile==m1.tile and m0.live==m1.live and m1.selector==m0.selector
  print('PASS native shell exact frame',base,len(m1.writes),'paired retires',m0.retires,m1.retires,flush=True)
 # A pending app stage cannot be destroyed by a desktop request.
 for addr in (3640,3616,3545,3526):
  m=CPU(l,3);m.ram[addr]=1;m.ram[4096:5436]=[0xface]*1340
  stop=m.desktop(raw)
  assert stop=='SHELL_START_OUTPUT' and m.ram[188]==48 and not m.writes and 7 not in m.selector_writes,(addr,stop,m.ram[188])
  assert m.ram[4992:5248]==[0xface]*256 and m.ram[addr]==1
  assert all(4708<=a<4715 for a,_ in m.stage) # existing command parser, not scene
  # At the actual scene boundary no payload or unrelated RAM writes.
  q=CPU(l,3);q.ram[addr]=1;q.ram[14048]=l['GFX_DESKTOP_DREW'][1];q.ram[4096:5436]=[0xface]*1340
  assert q.advance(raw,'GFX_DEMO_DRAW',('GFX_DESKTOP_DREW','DOS2T_SCENE_TRAP'))=='GFX_DESKTOP_DREW'
  assert q.ram[14050]==1 and not q.stage and q.ram[4096:5436]==[0xface]*1340 and not q.selector_writes
  print('PASS scene denied without touching live data',addr,flush=True)
 print('PASS DOS2t functional',hashlib.sha256(raw).hexdigest(),b['common_linked_words'],flush=True)
if __name__=='__main__':main()

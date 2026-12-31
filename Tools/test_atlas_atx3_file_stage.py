"""DOS2s actual linked ROM instruction-reference differential; not RTL."""
import struct,argparse,hashlib
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from hack_ref import Hack
from atlas_app import encode,TEXT
from atlas_atx3_file_stage import BASE,MARK,LENGTH,OWNER,MODE,BANK,IDX,ROLE,START,END

def build_candidates(font,*,dos_scene=False,app_begin=False,app_dispatch=False):
 opts=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True,file_gate_candidate=True,file_crc_candidate=True,file_async_candidate=True,file_dispatch_candidate=True,file_loader_banked_candidate=True)
 src=profile_source(font,True);old,_,ol,ob,_=build_rom(src,**opts);assert hashlib.sha256(old).hexdigest()==BASE
 raw,_,labels,budget,_=build_rom(src,**opts,file_app_stage_candidate=True,file_scene_banked_candidate=dos_scene or app_begin or app_dispatch,file_app_begin_candidate=app_begin or app_dispatch,file_app_dispatch_candidate=app_dispatch)
 print("DOS2s candidate",hashlib.sha256(raw).hexdigest(),"common",budget["common_linked_words"])
 return (old,ol,ob),(raw,labels,budget)
class CPU(Hack):
 def __init__(self,rom,labels):
  super().__init__();self.rom=rom;self.labels=labels;self.sel=3;self.data_sel=0x4567
  self.banks={b:[0xdead]*4096 for b in (208,209,210,211,212)}
  self.steps=0;self.stage_writes=[];self.mmio=[]
 def read(self,a):
  a&=32767
  if a==25760:return self.sel
  if a==25648:return self.data_sel
  if a==24709:return 0x8000
  if a in (25712,25713,25716,25722):return {25712:1,25713:4,25716:0,25722:self.labels['TIMER_ISR'][1]}[a]
  if a>=28672:return self.banks[self.data_sel&16383][a-28672]
  return super().read(a)
 def write(self,a,v):
  a&=32767;v&=65535
  if a==25760:self.sel=v;self.mmio.append((a,v));return
  if a==25648:self.data_sel=v;self.mmio.append((a,v));return
  if a>=28672:
   assert not self.data_sel&16384
   self.banks[self.data_sel&16383][a-28672]=v;return
  if START<=a<END:self.stage_writes.append((a,v))
  assert a<16384,(a,self.pc)
  super().write(a,v)
 def execute(self,entry,returns,limit=400000):
  self.pc=self.labels[entry][1];stop={self.labels[k][1]:k for k in returns}
  for i in range(limit):
   if self.pc in stop:return stop[self.pc],i
   self.step(self.rom[self.pc+(8192*self.sel if self.pc>=24576 else 0)])
   self.steps+=1
  raise AssertionError(('timeout',entry,self.pc))
def app(index,length,after='',heap=256):
 key=[(18,35),(1,0),(1,0x1234),(20,0),(1,1),(1,0xabcd),(20,0),
      (1,index),(1,length),(18,42)]
 if after=='duplicate':key += [(1,index),(1,length),(18,42)]
 if after=='fail':key += [(2,0)] # underflow
 key += [(1,0),(1,0xface),(20,0),(18,39),(21,0)]
 start=[(18,35),(18,39),(21,0)]
 code=[(18,32),(14,2+len(key))]+key+start
 return encode(code,TEXT,0,65535,heap,200)
def harness(raw,rom,labels):
 m=CPU(rom,labels);m.ram[20]=2;m.ram[44]=12;m.ram[131]=len(raw);m.ram[9664]=1;m.ram[3611]=7
 m.ram[4096:6144]=struct.unpack('<2048H',raw.ljust(4096,b'\0'))
 s,n=m.execute('SHELL_APP_BEGIN',('SHELL_APP_STARTED','SHELL_APP_ERROR','DOS2R_LOADER_TRAP','DOS_OWNER_STOP'))
 assert s=='SHELL_APP_STARTED' and m.ram[2804]==1 and m.ram[3610]==8 and m.ram[2806]==1,(s,m.ram[2804],m.sel,m.ram[3610])
 # Complete initial render epilogue, fixture supplies already verified
 # owner grant as in DOS2q. No app descriptor, payload, SYS or PC injected.
 m.ram[3527]=8;m.ram[3529]=1;m.ram[3521]=2;m.ram[3254]=1;m.ram[3341]=1
 s,n=m.execute('SHELL_APP_RENDER_OK',('KEY_POLL','DOS2R_LOADER_TRAP'))
 assert s=='KEY_POLL' and m.ram[155]==14
 m.ram[24]=1;m.ram[156]=0;m.ram[25]=65
 return m
def main():
 p=argparse.ArgumentParser();p.add_argument("--font",required=True,type=Path);a=p.parse_args()
 olds,news=build_candidates(a.font);old=struct.unpack('<90112H',olds[0]);rom=struct.unpack('<90112H',news[0]);labels=news[1]
 # Historical loader really rejects SYS42.
 raw=app(0,4)
 m=CPU(old,olds[1]);m.ram[20]=2;m.ram[44]=12;m.ram[131]=len(raw);m.ram[9664]=1;m.ram[4096:6144]=struct.unpack('<2048H',raw.ljust(4096,b'\0'))
 s,_=m.execute('SHELL_APP_BEGIN',('SHELL_APP_LOADED','DOS2R_LOADER_TRAP'));assert s=='SHELL_APP_LOADED' and m.ram[2785]==2
 cases=[('even',0,4,'',256,1),('odd',0,3,'',256,1),('maximum',0,512,'',256,1),('zero',0,0,'',256,6),('oversize',0,513,'',256,6),
        ('negindex',65535,1,'',256,6),('overrun',255,3,'',256,6),('edge',255,2,'',256,1),('duplicate',0,4,'duplicate',256,6),('failed-event',0,4,'fail',256,3)]
 for name,index,length,after,heap,want in cases:
  m=harness(app(index,length,after,heap),rom,labels)
  oldbank=m.ram[2806];oldstate=m.banks[208+oldbank][:];oldframe=m.banks[210+oldbank][:]
  m.ram[START:END]=[0xface]*256
  s,n=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2R_LOADER_TRAP','DOS_OWNER_STOP','FAIL'))
  assert s=='SHELL_APP_KEY_DONE' and m.ram[2804]==want,(name,s,m.ram[2804],m.ram[MARK],m.sel)
  assert m.ram[3616]==0 and m.ram[3526]==0 and m.ram[3525]==0 and m.ram[3523]==0 and m.ram[3524]==0
  if want==1:
   assert m.ram[MARK]==2 and m.ram[LENGTH]==length and m.ram[OWNER]==8 and m.ram[MODE]==1 and m.ram[BANK]==m.ram[2806]==0
   data=[0]*heap;data[0]=0x1234;data[1]=0xabcd
   exp=data[index:index+(length+1)//2]
   if length%2:exp[-1]&=255
   assert m.ram[START:END]==exp+[0]*(256-len(exp)),(name,m.ram[START:START+4],exp[:4])
   assert m.banks[208][64]==0xface # app mutated source after stage; copied bytes remain unchanged
   # Next event can't overwrite an unconsumed committed stage.
   m.ram[24]+=1;m.ram[25]=66
   s,_=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2R_LOADER_TRAP'))
   assert s=='SHELL_APP_KEY_DONE' and m.ram[2804]==10 and m.ram[MARK]==2 and m.ram[START:END]==exp+[0]*(256-len(exp))
   # Actual normal teardown scrubs before a new file-read/launch.
   s,_=m.execute('SHELL_APP_RESTORE',('DOS_OWNER_AFTER_RESTORE','DOS2R_LOADER_TRAP','DOS_OWNER_STOP','FAIL'))
   assert s=='DOS_OWNER_AFTER_RESTORE' and m.ram[MARK]==0 and all(v==0 for v in m.ram[START:END])
   s,_=m.execute('SHELL_APP_BEGIN',('SHELL_APP_LOADED','DOS2R_LOADER_TRAP','DOS_OWNER_STOP','FAIL'))
   assert s=='SHELL_APP_LOADED'
  else:
   assert m.ram[MARK]==0 and m.ram[2806]==oldbank and m.banks[208+oldbank]==oldstate and m.banks[210+oldbank]==oldframe
   if after:assert all(v==0 for v in m.ram[START:END]),(name,m.ram[START:START+4])
   else:assert m.ram[START:END]==[0xface]*256 and not m.stage_writes
  print('PASS DOS2s',name,'retires',n,flush=True)
 for name,addr,value in [('owner',3527,9),('mode',3529,2),('lease',3254,0),('file',3616,1)]:
  m=harness(app(0,4),rom,labels);m.ram[addr]=value;m.ram[START:END]=[0xface]*256
  s,n=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2R_LOADER_TRAP','DOS_OWNER_STOP','FAIL'))
  assert s=='DOS2R_LOADER_TRAP' and m.ram[MARK]==0 and not m.stage_writes,(name,s,m.ram[MARK])
  print('PASS DOS2s denied',name,flush=True)
 m=harness(app(0,4),rom,labels)
 s,_=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2R_LOADER_TRAP'))
 assert s=='SHELL_APP_KEY_DONE' and m.ram[MARK]==2
 stage=m.ram[START:END][:]
 s,_=m.execute('SHELL_APP_BEGIN',('SHELL_APP_LOADED','DOS2R_LOADER_TRAP','DOS_OWNER_STOP','FAIL'))
 assert s=='DOS2R_LOADER_TRAP' and m.ram[MARK]==2 and m.ram[START:END]==stage
 print('PASS DOS2s stale launch cannot scrub newly read file buffer')
if __name__=='__main__':main()

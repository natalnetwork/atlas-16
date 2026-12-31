"""Experimental native app BEGIN preparation, actual VM and text render."""
import argparse,hashlib,struct
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_atx3_file_stage import CPU as BaseCPU
from atlas_app import encode,TEXT

BASE='f6cf6e5292ce90b328426c89f4916c349d39995762e134c67443504c92005402'
TYPE,JOB=3653,3654
def builds(font,red=False):
 src=profile_source(font,True)
 raw,_,l,b,_=build_rom(src,**OPTS,file_scene_banked_candidate=True)
 assert hashlib.sha256(raw).hexdigest()==BASE
 if red:return raw,l,b
 raw,_,l,b,_=build_rom(src,**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True)
 return raw,l,b
def envelope(name=b'TEST.BIN',size=515,flags=0,op=1):
 return struct.pack('<HHI16s32s',op,flags,size,name,hashlib.sha256(b'example').digest())
def app(data,*,count=None,service=43,after=''):
 data=data.ljust((len(data)+1)//2*2,b'\0');words=struct.unpack('<%dH'%(len(data)//2),data)
 key=[(18,35)]
 for i,w in enumerate(words):key.extend([(1,i),(1,w),(20,0)])
 key += [(1,0),(1,len(data) if count is None else count),(18,service)]
 # Change the source name and digest after capture: descriptor must
 # be constructed only from the committed immutable private copy.
 key += [(1,4),(1,0xffff),(20,0),(1,12),(1,0xffff),(20,0)]
 if after=='duplicate':key += [(1,0),(1,len(data)),(18,service)]
 if after=='fail':key += [(2,0)]
 key += [(18,39),(21,0)]
 return encode([(18,32),(14,2+len(key))]+key+[(18,35),(18,39),(21,0)],TEXT,0,65535,256,500)

class CPU(BaseCPU):
 def __init__(self,rom,labels):
  super().__init__(rom,labels);self.text=[];self.text_open=False;self.text_commits=0;self.blocked_prep=False
 def read(self,a):
  a&=32767
  if a==24705:return 3 if self.text_open else 1
  if a==24707:return len(self.text)
  return super().read(a)
 def write(self,a,v):
  a&=32767;v&=65535
  if a==24704:
   if v==1:assert not self.text_open;self.text_open=True;self.text=[]
   elif v==2:assert self.text_open and self.text==[0x1e20]*3604;self.text_open=False;self.text_commits+=1
   elif v==3:self.text_open=False
   else:raise AssertionError(('text command',v))
   return
  if a==24706:
   assert self.text_open and len(self.text)<3604;self.text.append(v);return
  return super().write(a,v)
def launch(raw,lop):
 image,l,_=lop;m=CPU(struct.unpack('<90112H',image),l)
 m.ram[20]=2;m.ram[44]=12;m.ram[131]=len(raw);m.ram[9664]=1;m.ram[3611]=7
 m.ram[4096:6144]=struct.unpack('<2048H',raw.ljust(4096,b'\0'))
 s,_=m.execute('SHELL_APP_BEGIN',('SHELL_APP_STARTED','SHELL_APP_ERROR','DOS2R_LOADER_TRAP','DOS_OWNER_STOP'))
 if s!='SHELL_APP_STARTED':return m,s
 assert m.ram[2804]==1 and m.ram[3610]==8
 # Independently supplied already-qualified owner grant; no typed
 # descriptor, boot, epoch, data or TX inserted by fixture.
 m.ram[3527]=8;m.ram[3529]=1;m.ram[3521]=2;m.ram[3254]=1;m.ram[3341]=1
 s,_=m.execute('SHELL_APP_RENDER',('KEY_POLL','DOS2R_LOADER_TRAP','SHELL_APP_EXIT_ERROR'),limit=700000)
 assert s=='KEY_POLL' and m.ram[155]==14 and m.text_commits==1,s
 m.ram[24]=1;m.ram[156]=0;m.ram[25]=65
 return m,'STARTED'
def cases():
 yield 'normal',envelope(),None,1
 yield 'replace-max',envelope(name=b'ABCDEFGHIJKLMNOP',size=4194304,flags=1),None,1
 yield 'zero-length-file',envelope(size=0,name=b'A'),None,1
 yield 'name-padding',envelope(name=b'FILE_2-3.X'),None,1
 for name,data,count in [('lowercase',envelope(name=b'a.TXT'),None),('leading-symbol',envelope(name=b'_FOO'),None),
    ('embedded-zero',envelope(name=b'A\x00B'),None),('high-byte',envelope(name=b'A\x80'),None),
    ('empty-name',envelope(name=b''),None),('oversize-file',envelope(size=4194305),None),('bad-flags',envelope(flags=2),None),
    ('bad-op',envelope(op=2),None),('bad-count',envelope(),54),('odd-count',envelope(),55)]:
  yield name,data,count,2
def check_descriptor(m,data):
 op,flags,size,name,digest=struct.unpack('<HHI16s32s',data)
 assert m.ram[3616]==0 and m.ram[3617]==0 and m.ram[3618:3624]==[0]*6
 assert m.ram[3624:3639]==[op,flags,32,0,0,size&65535,size>>16,*struct.unpack('<8H',name)]
 assert m.ram[4736:4992]==list(struct.unpack('<16H',digest))+[0]*240
 assert m.ram[3640]==3 and m.ram[TYPE]==2 and m.ram[JOB]==1

def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--red',action='store_true');p.add_argument('--case');a=p.parse_args()
 lop=builds(a.font,a.red)
 for name,data,count,want in cases():
  if a.case and a.case!=name:continue
  m,s=launch(app(data,count=count),lop)
  assert s=='STARTED',('typed app loader must accept SYS43',s,m.ram[2785])
  m.ram[4992:5248]=[0xface]*256
  s,n=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2R_LOADER_TRAP','DOS_OWNER_STOP'))
  assert s=='SHELL_APP_KEY_DONE' and m.ram[2804]==1 and m.ram[3640]==2 and m.ram[TYPE]==2
  assert m.ram[3624:3639]==[0]*15 and m.ram[3616]==0 # no preparation before a render completes
  s,r=m.execute('SHELL_APP_RENDER',('KEY_POLL','DOS2R_LOADER_TRAP','DOS_OWNER_STOP','DOS2U_TRAP'),limit=1000000)
  assert s=='KEY_POLL' and m.text_commits==2 and m.ram[JOB]==want,(name,s,m.ram[JOB],m.ram[3640])
  if want==1:
   check_descriptor(m,data)
   # Repeat render may neither re-arm nor duplicate the native job.
   s,_=m.execute('SHELL_APP_RENDER',('KEY_POLL','DOS2U_TRAP'),limit=1000000);assert s=='KEY_POLL'
   check_descriptor(m,data)
  else:
   assert m.ram[3640]==0 and m.ram[TYPE]==0 and m.ram[3616:3640]==[0]*24
   assert not any(m.ram[4992:5248])
  s,_=m.execute('SHELL_APP_RESTORE',('DOS_OWNER_AFTER_RESTORE','DOS2U_TRAP','DOS2R_LOADER_TRAP','DOS_OWNER_STOP'))
  assert s=='DOS_OWNER_AFTER_RESTORE' and m.ram[3640:3659]==[0]*19 and m.ram[3616:3640]==[0]*24
  if want==1:assert not any(m.ram[4736:5248])
  print('PASS DOS2u',name,'event retires',n,'render retires',r,flush=True)
  if a.red:break
 if not a.case and not a.red:
  for after,want in [('duplicate',6),('fail',3)]:
   m,s=launch(app(envelope(),after=after),lop);assert s=='STARTED'
   s,_=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2U_TRAP','DOS2R_LOADER_TRAP'))
   assert s=='SHELL_APP_KEY_DONE' and m.ram[2804]==want and m.ram[3640:3659]==[0]*19
   assert not any(m.ram[4992:5248]) and m.ram[3616:3640]==[0]*24
   print('PASS DOS2u failed typed event scrub',after,flush=True)
  for fault,addr,val in [('owner',3527,9),('mode',3529,2),('no-grant',3254,0),('armed',3616,1),('stale-descriptor',3624,4),('wrong-marker',3640,1)]:
   m,s=launch(app(envelope()),lop);assert s=='STARTED'
   s,_=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2U_TRAP'));assert s=='SHELL_APP_KEY_DONE'
   m.ram[addr]=val
   s,_=m.execute('SHELL_APP_RENDER',('KEY_POLL','DOS2U_TRAP','SHELL_APP_EXIT_ERROR'),limit=1000000)
   assert s=='DOS2U_TRAP' and m.ram[JOB]==0 and m.ram[3624]==(4 if fault=='stale-descriptor' else 0),(fault,s,m.ram[JOB])
   print('PASS DOS2u render scope trap',fault,flush=True)
  m,s=launch(app(envelope()),lop);assert s=='STARTED'
  s,_=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2U_TRAP'));assert s=='SHELL_APP_KEY_DONE'
  s,_=m.execute('SHELL_APP_RENDER',('KEY_POLL','DOS2U_TRAP'),limit=1000000);assert s=='KEY_POLL';check_descriptor(m,envelope())
  before=m.ram[4736:5248]
  s,_=m.execute('SHELL_APP_BEGIN',('SHELL_APP_LOADED','DOS2R_LOADER_TRAP','DOS2U_TRAP','DOS_OWNER_STOP'))
  assert s=='DOS2R_LOADER_TRAP' and m.ram[4736:5248]==before
  print('PASS DOS2u stale launch cannot scrub prepared data',flush=True)
 print('PASS DOS2u typed BEGIN',hashlib.sha256(lop[0]).hexdigest(),lop[2]['common_linked_words'])
if __name__=='__main__':main()

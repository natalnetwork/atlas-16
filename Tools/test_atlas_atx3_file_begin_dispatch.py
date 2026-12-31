"""Private actual native prepared BEGIN to checked grant handoff."""
import argparse,hashlib,struct,os,sys,importlib.util
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_atx3_file_begin import CPU,app,envelope

BASE='ce83caa94aa68c490edcccab1db4350142a1ef27d6a3e66fbc62409c4e8005e5'
ECHO=26320;BSTATE=3659;BOOT=0x0123456789abcdef;EPOCH=0x12345678
def candidate(font,red=False,*,banked=False,bank_red=False):
 if os.environ.get('ATLAS_APP_DISPATCH_SOURCE'):
  spec=importlib.util.spec_from_file_location('atlas_atx3_file_begin_dispatch',os.environ['ATLAS_APP_DISPATCH_SOURCE']);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 src=profile_source(font,True)
 raw,_,l,b,_=build_rom(src,**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True);assert hashlib.sha256(raw).hexdigest()==BASE
 if red:return raw,l,b
 raw,_,l,b,_=build_rom(src,**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True)
 if banked and not bank_red:
  assert hashlib.sha256(raw).hexdigest()=='5413c4251cc87d2d93294f204fda8fc73171d4fbe5f4c9f0412fcbd0aa36c1cd'
  raw,_,l,b,_=build_rom(src,**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True)
 return raw,l,b
class EchoCPU(CPU):
 def __init__(self,rom,labels,kind):
  super().__init__(rom,labels);self.kind=kind;self.echo_reads=[];self.echo_pages=[]
 def read(self,a):
  a&=32767
  if ECHO<=a<ECHO+8:
   i=a-ECHO;self.echo_reads.append(i);self.echo_pages.append(self.sel)
   if self.kind=='absent':return 0
   if self.kind=='lost' and len(self.echo_reads)>5:return 0
   return [1,9 if self.kind=='foreign' else 8,*[(BOOT>>(16*k))&65535 for k in range(4)],EPOCH&65535,EPOCH>>16][i]
  return super().read(a)
def run(lop,kind):
 raw,l,_=lop;m=EchoCPU(struct.unpack('<90112H',raw),l,kind);exe=app(envelope())
 m.ram[20]=2;m.ram[44]=12;m.ram[131]=len(exe);m.ram[9664]=1;m.ram[3611]=7
 m.ram[4096:6144]=struct.unpack('<2048H',exe.ljust(4096,b'\0'))
 s,_=m.execute('SHELL_APP_BEGIN',('SHELL_APP_STARTED','SHELL_APP_ERROR','DOS2R_LOADER_TRAP','DOS_OWNER_STOP'))
 assert s=='SHELL_APP_STARTED'
 m.ram[3527]=8;m.ram[3529]=1;m.ram[3521]=2;m.ram[3254]=1;m.ram[3341]=1
 s,_=m.execute('SHELL_APP_RENDER',('KEY_POLL','SHELL_APP_EXIT_ERROR'),limit=700000);assert s=='KEY_POLL'
 m.ram[24]=1;m.ram[156]=0;m.ram[25]=65
 s,_=m.execute('SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2R_LOADER_TRAP'));assert s=='SHELL_APP_KEY_DONE'
 stops=('KEY_POLL','DOS2K_CALL','DOS2U_TRAP','DOS2R_LOADER_TRAP','DOS_OWNER_STOP')
 if 'DOS2W_TRAP' in l:stops+=('DOS2W_TRAP',)
 s,n=m.execute('SHELL_APP_RENDER',stops,limit=1000000)
 return m,s,n
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--red',action='store_true');p.add_argument('--banked',action='store_true');p.add_argument('--bank-red',action='store_true');a=p.parse_args()
 lop=candidate(a.font,a.red,banked=a.banked or a.bank_red,bank_red=a.bank_red)
 for kind in ('valid','absent','foreign','lost'):
  m,s,n=run(lop,kind)
  if kind=='valid':
   assert s=='DOS2K_CALL' and m.ram[3616]==1 and m.ram[BSTATE]==1,('trusted BEGIN not dispatched',s,m.ram[3616],m.ram[BSTATE])
   assert m.ram[3618:3624]==[(BOOT>>(16*k))&65535 for k in range(4)]+[EPOCH&65535,EPOCH>>16]
   assert m.ram[3640]==3 and m.ram[3654]==1 and m.text_commits==2
   if a.banked or a.bank_red:assert m.echo_pages==[7]*16,('bank7 echo missing',m.echo_pages)
  elif kind=='absent':
   assert s=='KEY_POLL' and m.ram[3616]==m.ram[BSTATE]==0 and m.ram[3640]==3
  else:
   assert s=='DOS2W_TRAP' and m.ram[3616]==m.ram[BSTATE]==0 and not any(m.ram[3618:3624])
  print('PASS DOS2w',kind,'render retires',n,'echo reads',len(m.echo_reads),flush=True)
if __name__=='__main__':main()

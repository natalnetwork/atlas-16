#!/usr/bin/env python3
"""Strict CID grammar on x86/A9; no device access."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cross',type=Path,default=ROOT.parent/'toolchain/arm-cross');p.add_argument('--qemu',type=Path,default=ROOT.parent/'toolchain/qemu-arm-offline/runtime/usr/bin/qemu-arm');a=p.parse_args()
 c=a.cross.resolve();q=a.qemu.resolve()
 for path,digest in {q:'94f4d938a299230026c759b348a5c8f8eaf05969ee5d7a6819598de8c6d342bb',c/'usr/bin/arm-linux-gnueabihf-gcc-14':'c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'}.items():
  assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,path
 env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
 base=ROOT/'Software/tools';src=base/'atlas_sd_boot_card.c'
 args=['-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base),'-ffunction-sections','-fdata-sections','-Wl,--gc-sections',str(ROOT/'Tools/atlas_sd_cid_fixture.c'),*map(str,[base/n for n in ('atlas_sd_layout_live.c','atlas_sd_layout.c','atlas_vfat_device_scope.c')])]
 arm=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','--sysroot='+str(c)]
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);out=[]
  for arch,cc,extra,runner in [('x86','gcc',['-fsanitize=undefined','-fno-sanitize-recover=all'],[]),('arm',str(c/'usr/bin/arm-linux-gnueabihf-gcc-14'),arm,[str(q),'-cpu','cortex-a9','-L','/',str(c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3'),'--library-path',str(c/'usr/arm-linux-gnueabihf/lib')])]:
   exe=d/arch;subprocess.run([cc,*args,*extra,str(src),'-o',str(exe)],check=True,env=env)
   r=subprocess.run([*runner,str(exe)],capture_output=True,env=env);assert r.returncode==0,(arch,r.stdout,r.stderr);out.append(r.stdout);print(arch,r.stdout.decode().strip())
  assert out[0]==out[1];print('Paired SHA256',hashlib.sha256(out[0]).hexdigest())
  original=src.read_text()
  for label,old,new in (
   ('all-zero and all-ones','nonzero!=0&&nonones!=0','nonzero!=0||nonones!=0'),
   ('uppercase hex accepted',"c>='a'&&c<='f'?(int)(c-'a'+10):-1","c>='a'&&c<='f'?(int)(c-'a'+10):c>='A'&&c<='F'?(int)(c-'A'+10):-1"),
   ('truncated length','n==33','n>=32'),
   ('missing newline',"s[32]=='\\n'","1"),
   ('failure retains output','memset(out,0,16);return 0;','return 0;')):
   assert original.count(old)==1,label
   m=d/'mutant.c';m.write_text(original.replace(old,new));exe=d/'mutant'
   subprocess.run(['gcc',*args,str(m),'-o',str(exe)],check=True,env=env)
   r=subprocess.run([str(exe)],capture_output=True,env=env);assert r.returncode!=0,label
   print('PASS compiling mutation rejected:',label)
if __name__=='__main__':main()

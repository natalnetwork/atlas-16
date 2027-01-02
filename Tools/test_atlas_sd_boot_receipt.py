#!/usr/bin/env python3
"""Portable future U-Boot receipt wire/state; pure x86/A9 only."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cross',type=Path,default=ROOT.parent/'toolchain/arm-cross');p.add_argument('--qemu',type=Path,default=ROOT.parent/'toolchain/qemu-arm-offline/runtime/usr/bin/qemu-arm');a=p.parse_args()
 c=a.cross.resolve();q=a.qemu.resolve()
 for path,digest in {q:'94f4d938a299230026c759b348a5c8f8eaf05969ee5d7a6819598de8c6d342bb',c/'usr/bin/arm-linux-gnueabihf-gcc-14':'c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'}.items():
  assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,path
 env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
 base=ROOT/'Software/boot';src=base/'atlas_sd_boot_receipt.c';args=['-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base),str(ROOT/'Tools/test_atlas_sd_boot_receipt.c')]
 arm=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','--sysroot='+str(c)]
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);out=[]
  for arch,cc,extra,runner in [('x86','gcc',['-fsanitize=undefined','-fno-sanitize-recover=all'],[]),('arm',str(c/'usr/bin/arm-linux-gnueabihf-gcc-14'),arm,[str(q),'-cpu','cortex-a9','-L','/',str(c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3'),'--library-path',str(c/'usr/arm-linux-gnueabihf/lib')])]:
   exe=d/arch;subprocess.run([cc,*args,*extra,str(src),'-o',str(exe)],check=True,env=env)
   r=subprocess.run([*runner,str(exe)],capture_output=True,env=env);assert r.returncode==0,(arch,r.stdout,r.stderr);out.append(r.stdout);print(arch,r.stdout.decode().strip())
  assert out[0]==out[1];print('Paired SHA256',hashlib.sha256(out[0]).hexdigest())
  obj=d/'boot.o';subprocess.run([str(c/'usr/bin/arm-linux-gnueabihf-gcc-14'),'-std=c11','-O2','-Wall','-Wextra','-Werror','-ffreestanding','-fno-builtin',*arm,'-I'+str(base),'-c',str(src),'-o',str(obj)],check=True,env=env)
  r=subprocess.run(['readelf','-Ws',str(obj)],capture_output=True,text=True,check=True)
  undefined=[line for line in r.stdout.splitlines() if ' UND ' in line and line.split()[-1]!='UND']
  assert not undefined,undefined
  print('PASS freestanding Cortex-A9 object with no unresolved symbols')
  original=src.read_text()
  for label,old,new in (
   ('wrong order','stage!=s->next||','0||'),
   ('CID/geometry drift','(stage&&!same_obs(&s->pinned,o))','(stage&&0&&!same_obs(&s->pinned,o))'),
   ('nonce mismatch','!equal(r+16,nonce,16)||','0||'),
   ('kernel pin mismatch','!equal(r+64,kernel,32)||','0||'),
   ('DTB pin mismatch','!equal(r+96,dtb,32))','0)'),
   ('CID endian word order','put32(out+i*4,o->cid[i])','put32(out+i*4,o->cid[3-i])'),
   ('missing launch facts','flags!=ASBR_REQUIRED||','0||'),
   ('receipt replay','if(!s||s->used||s->failed)return 0;\n    s->used=1;','if(!s||s->failed)return 0;\n    s->used=1;')):
   assert original.count(old)==1,label
   m=d/'mutant.c';m.write_text(original.replace(old,new));exe=d/'mutant'
   subprocess.run(['gcc',*args,str(m),'-o',str(exe)],check=True,env=env)
   r=subprocess.run([str(exe)],capture_output=True,env=env);assert r.returncode!=0,label
   print('PASS compiling mutation rejected:',label)
if __name__=='__main__':main()

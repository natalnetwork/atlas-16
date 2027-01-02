#!/usr/bin/env python3
"""Typed Classic loader on x86 and emulated Cortex-A9; file-only fixtures."""
import argparse,hashlib,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
from atlas_classic_rom import pack
from hackasm import first_pass,second_pass
def golden():
 words=[0]*32768
 def at(addr,asm):
  lines=asm.splitlines();w=[int(x,2) for x in second_pass(lines,first_pass(lines))]
  words[addr:addr+len(w)]=w
 at(0,'@24576\n0;JMP')
 at(24576,'@KBD\nD=M\n@SCREEN\nM=D\n@12345\nD=A\n@16\nM=D\n@32767\n0;JMP')
 at(32767,'@321')
 raw,rec=pack(''.join(f'{w:016b}\n' for w in words).encode())
 assert rec['sha256']=='2108df296e8a8d3b35fe91f951d5eec08c21a1fe1fca197cc5a9f53a31105931'
 return raw
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--cross',type=Path,default=ROOT.parent/'toolchain/arm-cross')
 p.add_argument('--qemu',type=Path,default=ROOT.parent/'toolchain/qemu-arm-offline/runtime/usr/bin/qemu-arm')
 p.add_argument('--openssl',type=Path,default=ROOT.parent/'toolchain/armhf-openssl/runtime')
 a=p.parse_args();cross,qemu,ssl=map(Path.resolve,(a.cross,a.qemu,a.openssl))
 cc=cross/'usr/bin/arm-linux-gnueabihf-gcc-14';ld=cross/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3';lib=ld.parent;crypto=ssl/'usr/lib/arm-linux-gnueabihf'
 pins={qemu:'94f4d938a299230026c759b348a5c8f8eaf05969ee5d7a6819598de8c6d342bb',cc:'c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8',
  ld:'ca2b396825098cf0997921b8f8e89529b662b4814e5619c95c689c93e35b7fa9',lib/'libc.so.6':'2f6370faf28af181c727b3817c475888ed108714e57c0076f71081fe3de13e34',
  crypto/'libcrypto.so.3':'8733b9b09d265a82ef529b14015d451309efbc53cc56b0c2fe943d47b41c442d'}
 for f,h in pins.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==h,f
 env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
 src=ROOT/'Software/tools/atlas_atc1_loader.c';test=ROOT/'Tools/test_atlas_atc1_loader.c'
 common=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src.parent),str(test)]
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);pc=d/'pc';arm=d/'arm';payload=d/'golden.bin';payload.write_bytes(golden())
  subprocess.run(['gcc',*common,'-fsanitize=undefined','-fno-sanitize-recover=all',str(src),'-lcrypto','-o',str(pc)],check=True)
  subprocess.run([str(cc),*common,'--sysroot='+str(cross),'-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard',
   '-I'+str(ssl/'usr/include'),'-I'+str(ssl/'usr/include/arm-linux-gnueabihf'),str(src),'-L'+str(crypto),
   '-Wl,-rpath-link,'+str(crypto),'-lcrypto','-o',str(arm)],env=env,check=True)
  runner=[str(qemu),'-cpu','cortex-a9','-L','/',str(ld),'--library-path',str(lib)+':'+str(crypto)]
  for name,args in [('synthetic',[]),('original Hack',[str(payload)])]:
   x=subprocess.check_output([str(pc),*args],timeout=60)
   y=subprocess.check_output([*runner,str(arm),*args],env=env,timeout=120)
   assert x==y,(x,y);print(name,hashlib.sha256(x).hexdigest(),flush=True)
   if name=='original Hack':print(x.decode().strip())
  original=src.read_text()
  mutants=[
   ('wrong capability','s->capability!=ATLAS_ATC1_CAPABILITY||',''),
   ('wrong owner','s->lease_id!=c->lease_id||',''),
   ('wrong trusted digest','memcmp(s->trusted_digest,c->pin,32)||',''),
   ('unstable snapshot','||!equal_snapshot(s,&again)','||(!equal_snapshot(s,&again)&&0)'),
   ('wrong response epoch','out.epoch!=ep||',''),
   ('unstable reply','||!equal_reply(&out,&again)','||(!equal_reply(&out,&again)&&0)'),
   ('release before ACK','expect(c,pending,ep,next,true)||','(expect(c,pending,ep,next,true)&&0)||'),
   ('omit ACK failure','c->io->acknowledge(c->io->context,&out)||','(c->io->acknowledge(c->io->context,&out)&&0)||'),
   ('ignore malformed Hack opcode','if(w>=0x8000&&w<0xe000)','if(w>=0x8000&&w<0xe000&&0)'),
   ('skip terminal revoke','lost:io->revoke(io->context);','lost:(void)io;')
  ]
  for label,old,new in mutants:
   assert original.count(old)==(2 if label=='release before ACK' else 1),(label,original.count(old))
   f=d/'fault.c';f.write_text(original.replace(old,new));exe=d/'mut'
   subprocess.run(['gcc',*common,str(f),'-lcrypto','-o',str(exe)],check=True)
   r=subprocess.run([str(exe),str(payload)],capture_output=True,timeout=60)
   assert r.returncode!=0,label
   print('PASS compiling weakened contract rejected:',label)
if __name__=='__main__':main()

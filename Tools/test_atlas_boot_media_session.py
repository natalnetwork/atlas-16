#!/usr/bin/env python3
"""One-shot sealed boot media + typed guard + service, PC/ARM parity."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run(arm,mutations=False):
 cc=arm/'bin/arm-linux-gnueabihf-gcc-14';qemu=arm/'bin/qemu-arm'
 env=dict(os.environ,LD_LIBRARY_PATH=str(arm/'lib/x86_64-linux-gnu'))
 src=[str(ROOT/'Tools/test_atlas_boot_media_session.c')]+[str(ROOT/'Software/tools'/f'{s}.c') for s in ('atlas_boot_media_session','atlas_boot_disk','atlas_disk_image','atlas_boot_sector_guard','atlas_sector_service')]
 flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic']
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);pc=d/'pc';target=d/'arm';lib=arm/'lib/arm-linux-gnueabihf'
  subprocess.run(['cc',*flags,'-fsanitize=undefined','-fno-sanitize-recover=all',*src,'-lcrypto','-o',str(pc)],check=True)
  subprocess.run([str(cc),'--sysroot='+str(arm.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,'-I'+str(arm/'include'),'-I'+str(arm/'include/arm-linux-gnueabihf'),*src,'-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lcrypto','-o',str(target)],env=env,check=True)
  raw=bytes((i*37+17)&255 for i in range(1536));digest=hashlib.sha256(raw).hexdigest();results=[]
  for name,cmd in (('pc',[str(pc)]),('arm',[str(qemu),'-cpu','cortex-a9','-L',str(arm/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(lib),str(target)])):
   p=d/(name+'-image');p.write_bytes(raw);results.append(subprocess.check_output([*cmd,str(p),digest],env=env,text=True,timeout=30));assert p.read_bytes()==raw
  assert results[0]==results[1] and 'PASS immutable boot-media single lifetime' in results[0]
  print(results[0],end='');print('PASS identical PC UBSan/ARM QEMU boot-media composition; no hardware authority')
  if mutations:
   original=Path(src[1]).read_text()
   variants=(('allow stale continuation','if(r!=ATLAS_SERVICE_IDLE&&r!=ATLAS_SERVICE_COMPLETE&&','if(r!=ATLAS_SERVICE_IDLE&&r!=ATLAS_SERVICE_COMPLETE&&r!=ATLAS_SERVICE_STALE&&'),
             ('forget sealed FD close','if(m->owns_disk){atlas_image_close(&m->disk);m->owns_disk=false;}','if(m->owns_disk){m->owns_disk=false;}'),
             ('ordinary writable-capable service','atlas_sector_service_arm_readonly(&m->service,','atlas_sector_service_arm(&m->service,'),
             ('ignore local stop','local_close(m);m->stage=ATLAS_BOOT_MEDIA_STOPPED;','m->stage=ATLAS_BOOT_MEDIA_STOPPED;'))
   for i,(name,old,new) in enumerate(variants):
    assert original.count(old)==1;bad=d/f'mutation{i}.c';bad.write_text(original.replace(old,new));exe=d/f'mutation{i}';p=d/f'mutation-image{i}';p.write_bytes(raw)
    subprocess.run(['cc',*flags,'-fsanitize=undefined','-fno-sanitize-recover=all','-I'+str(ROOT/'Software/tools'),src[0],str(bad),*src[2:],'-lcrypto','-o',str(exe)],check=True)
    result=subprocess.run([str(exe),str(p),digest],capture_output=True,text=True,timeout=30)
    assert result.returncode==1 and 'FAIL' in result.stderr,(name,result.returncode,result.stderr)
    print('REJECTED',name,result.stderr.strip())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--arm-root',type=Path,default=ROOT.parent/'toolchain/arm-cross/usr');p.add_argument('--mutations',action='store_true');a=p.parse_args();run(a.arm_root.resolve(),a.mutations)

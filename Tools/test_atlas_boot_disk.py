#!/usr/bin/env python3
"""PC UBSan and Cortex-A9 QEMU exact immutable boot-medium snapshot tests."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run(arm):
 cc=arm/'bin/arm-linux-gnueabihf-gcc-14';qemu=arm/'bin/qemu-arm';env=dict(os.environ,LD_LIBRARY_PATH=str(arm/'lib/x86_64-linux-gnu'))
 src=[str(ROOT/p) for p in ('Tools/test_atlas_boot_disk.c','Software/tools/atlas_boot_disk.c','Software/tools/atlas_disk_image.c')]
 flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic']
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);pc=d/'pc';target=d/'arm';pcfault=d/'pcfault';armfault=d/'armfault'
  faultsrc=[str(ROOT/p) for p in ('Tools/test_atlas_boot_disk_fault.c','Software/tools/atlas_disk_image.c')]
  subprocess.run(['cc',*flags,'-fsanitize=undefined','-fno-sanitize-recover=all',*src,'-lcrypto','-o',str(pc)],check=True)
  subprocess.run(['cc',*flags,'-fsanitize=undefined','-fno-sanitize-recover=all',*faultsrc,'-lcrypto','-o',str(pcfault)],check=True)
  ccargs=[str(cc),'--sysroot='+str(arm.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,'-I'+str(arm/'include'),'-I'+str(arm/'include/arm-linux-gnueabihf')]
  link=['-L'+str(arm/'lib/arm-linux-gnueabihf'),'-Wl,-rpath-link,'+str(arm/'lib/arm-linux-gnueabihf'),'-lcrypto']
  subprocess.run([*ccargs,*src,*link,'-o',str(target)],env=env,check=True)
  subprocess.run([*ccargs,*faultsrc,*link,'-o',str(armfault)],env=env,check=True)
  raw=bytes((i*37+17)&255 for i in range(1536));digest=hashlib.sha256(raw).hexdigest();outputs=[];faults=[]
  qargs=[str(qemu),'-cpu','cortex-a9','-L',str(arm/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(arm/'lib/arm-linux-gnueabihf')]
  for name,cmd,badcmd in (('pc',[str(pc)],[str(pcfault)]),('arm',[*qargs,str(target)],[*qargs,str(armfault)])):
   w=d/(name+'-fixture');w.mkdir();p=w/'image';p.write_bytes(raw);link=w/'link';link.symlink_to(p)
   over=w/'oversize';over.touch();os.truncate(over,32769*512);short=w/'short';short.write_bytes(b'X')
   faults.append(subprocess.check_output(badcmd+[str(p),digest],text=True,env=env,timeout=30))
   output=subprocess.check_output(cmd+[str(p),digest,str(link),str(over),str(short)],text=True,env=env,timeout=30);outputs.append(output)
  assert faults[0]==faults[1] and 'PASS corrupted internal copy rejected' in faults[0];print(faults[0],end='')
  assert outputs[0]==outputs[1] and 'PASS sealed exact boot-disk snapshot' in outputs[0];print(outputs[0],end='');print('PASS identical PC UBSan/ARM QEMU boot-disk evidence; no physical media accessed')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--arm-root',type=Path,default=ROOT.parent/'toolchain/arm-cross/usr');a=p.parse_args();run(a.arm_root.resolve())

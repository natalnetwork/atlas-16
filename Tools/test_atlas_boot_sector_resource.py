#!/usr/bin/env python3
"""PC UBSan/ARM QEMU exact companion map validator; synthetic evidence only."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run(arm):
 cc=arm/'bin/arm-linux-gnueabihf-gcc-14';q=arm/'bin/qemu-arm';env=dict(os.environ,LD_LIBRARY_PATH=str(arm/'lib/x86_64-linux-gnu'));src=[str(ROOT/p) for p in ('Tools/test_atlas_boot_sector_resource.c','Software/driver/atlas_boot_sector_resource.c','Software/driver/atlas_hps_resource_map.c')];flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic']
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);pc=d/'pc';a=d/'arm';subprocess.run(['cc',*flags,'-fsanitize=undefined','-fno-sanitize-recover=all',*src,'-lcrypto','-o',str(pc)],check=True)
  subprocess.run([str(cc),'--sysroot='+str(arm.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,'-I'+str(arm/'include'),'-I'+str(arm/'include/arm-linux-gnueabihf'),*src,'-L'+str(arm/'lib/arm-linux-gnueabihf'),'-Wl,-rpath-link,'+str(arm/'lib/arm-linux-gnueabihf'),'-lcrypto','-o',str(a)],check=True,env=env)
  x=subprocess.check_output([str(pc)],text=True,timeout=10);y=subprocess.check_output([str(q),'-cpu','cortex-a9','-L',str(arm/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(arm/'lib/arm-linux-gnueabihf'),str(a)],text=True,env=env,timeout=10);assert x==y and 'PASS restricted companion resource validation' in x;print(x,end='');print('PASS identical PC UBSan/ARM companion map validation')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--arm-root',type=Path,default=ROOT.parent/'toolchain/arm-cross/usr');a=p.parse_args();run(a.arm_root.resolve())

#!/usr/bin/env python3
"""PC UBSan and Cortex-A9 QEMU typed boot-sector policy parity."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run(arm):
 cc=arm/'bin/arm-linux-gnueabihf-gcc-14';qemu=arm/'bin/qemu-arm';env=dict(os.environ,LD_LIBRARY_PATH=str(arm/'lib/x86_64-linux-gnu'))
 src=[str(ROOT/p) for p in ('Tools/test_atlas_boot_sector_guard.c','Software/tools/atlas_boot_sector_guard.c')];flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic']
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);pc=d/'pc';target=d/'arm';subprocess.run(['cc',*flags,'-fsanitize=undefined','-fno-sanitize-recover=all',*src,'-o',str(pc)],check=True)
  subprocess.run([str(cc),'--sysroot='+str(arm.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,'-I'+str(arm/'include'),'-I'+str(arm/'include/arm-linux-gnueabihf'),*src,'-o',str(target)],env=env,check=True)
  a=subprocess.check_output([str(pc)],text=True,timeout=10);b=subprocess.check_output([str(qemu),'-cpu','cortex-a9','-L',str(arm/'arm-linux-gnueabihf'),str(target)],text=True,env=env,timeout=10);assert a==b and 'PASS boot sector typed guard' in a;print(a,end='');print('PASS identical PC UBSan/ARM typed guard results')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--arm-root',type=Path,default=ROOT.parent/'toolchain/arm-cross/usr');a=p.parse_args();run(a.arm_root.resolve())

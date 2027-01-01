#!/usr/bin/env python3
"""C typed ATB2 and actual AFSM5/KIO adapters, synthetic target on PC/ARM."""
import argparse, os, re, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--arm-root',type=Path,default=ROOT.parent/'toolchain/arm-cross/usr');a=p.parse_args()
 arm=a.arm_root.resolve();gcc=arm/'bin/arm-linux-gnueabihf-gcc-14';qemu=arm/'bin/qemu-arm'
 env={**os.environ,'LD_LIBRARY_PATH':str(arm/'lib/x86_64-linux-gnu')}
 common=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffunction-sections','-fdata-sections']
 sw=ROOT/'Software/tools'
 with tempfile.TemporaryDirectory() as td:
  for name,src in [('typed',['atlas_atb2_loader.c']),('protected',['atlas_atb2_loader.c','atlas_atb2_protected_loader.c','atlas_hps_device_client.c','atlas_file_admin_client.c'])]:
   test=ROOT/'Tools'/('test_atlas_atb2_loader.c' if name=='typed' else 'test_atlas_atb2_protected_loader.c')
   sources=[str(test),*[str(sw/s) for s in src]]
   host=Path(td)/'pc';target=Path(td)/'arm'
   subprocess.run(['cc',*common,'-fsanitize=undefined','-fno-sanitize-recover=all',*sources,'-Wl,--gc-sections','-lcrypto','-o',str(host)],check=True)
   subprocess.run([str(gcc),'--sysroot='+str(arm.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*common,'-I'+str(arm/'include'),'-I'+str(arm/'include/arm-linux-gnueabihf'),*sources,'-Wl,--gc-sections','-L'+str(arm/'lib/arm-linux-gnueabihf'),'-Wl,-rpath-link,'+str(arm/'lib/arm-linux-gnueabihf'),'-lcrypto','-o',str(target)],env=env,check=True)
   x=subprocess.check_output([str(host)],text=True,timeout=60)
   y=subprocess.check_output([str(qemu),'-cpu','cortex-a9','-L',str(arm/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(arm/'lib/arm-linux-gnueabihf'),str(target)],env=env,text=True,timeout=120)
   # Heartbeat count intentionally includes monotonic time not just transfers;
   # each architecture validates its minimum and all exact register counts.
   norm=lambda t: re.sub(r'\d+ heartbeat calls','<time-dependent> heartbeat calls',t)
   assert norm(x)==norm(y),(x,y);print(x.strip(),'[host = ARM/QEMU excluding time-driven heartbeat count]',flush=True)
if __name__=='__main__':main()

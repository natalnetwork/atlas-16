#!/usr/bin/env python3
"""Actual typed C loader/manager/HID runtime and selected-node adapter, synthetic only."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--arm-root',type=Path,default=ROOT.parent/'toolchain/arm-cross/usr');a=p.parse_args()
 arm=a.arm_root.resolve();gcc=arm/'bin/arm-linux-gnueabihf-gcc-14';qemu=arm/'bin/qemu-arm'
 env={**os.environ,'LD_LIBRARY_PATH':str(arm/'lib/x86_64-linux-gnu')}
 common=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffunction-sections','-fdata-sections']
 sw=ROOT/'Software/tools'
 src=['atlas_protected_hid_session.c','atlas_atb2_loader.c','atlas_atb2_protected_loader.c','atlas_hps_device_client.c','atlas_file_admin_client.c','atlas_hid_client.c']
 linux=['atlas_protected_hid_linux.c','atlas_linux_keyboard.c','atlas_keyboard_input.c','atlas_linux_protected_mouse.c','atlas_protected_mouse_input.c']
 with tempfile.TemporaryDirectory() as td:
  for name,extra in [('session',[]),('linux_paths',linux)]:
   test=ROOT/'Tools'/f'test_atlas_protected_hid_{name}.c'
   sources=[str(test),*[str(sw/s) for s in src+extra]]
   host=Path(td)/'pc';target=Path(td)/'arm'
   subprocess.run(['cc',*common,'-fsanitize=undefined','-fno-sanitize-recover=all',*sources,'-Wl,--gc-sections','-lcrypto','-o',str(host)],check=True)
   subprocess.run([str(gcc),'--sysroot='+str(arm.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*common,'-I'+str(arm/'include'),'-I'+str(arm/'include/arm-linux-gnueabihf'),*sources,'-Wl,--gc-sections','-L'+str(arm/'lib/arm-linux-gnueabihf'),'-Wl,-rpath-link,'+str(arm/'lib/arm-linux-gnueabihf'),'-lcrypto','-o',str(target)],env=env,check=True)
   x=subprocess.check_output([str(host)],text=True,timeout=60)
   y=subprocess.check_output([str(qemu),'-cpu','cortex-a9','-L',str(arm/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(arm/'lib/arm-linux-gnueabihf'),str(target)],env=env,text=True,timeout=180)
   assert x==y,(x,y);print(x.strip(),'[PC UBSan = Cortex-A9 QEMU]',flush=True)
if __name__=='__main__':main()

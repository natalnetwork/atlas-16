#!/usr/bin/env python3
"""Offline source CLI on PC and Cortex-A9 QEMU; no device/FPGA access."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PIN='7a2ee90a2462482ecc29dd419a48a503e6c63f569d26b4d0990019ade4864b43'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',required=True,type=Path);p.add_argument('--experimental-coldclear',action='store_true');p.add_argument('--arm-root',type=Path,default=ROOT.parent/'toolchain/arm-cross/usr');a=p.parse_args()
 old=a.rom.read_bytes();assert len(old)==180224 and hashlib.sha256(old).hexdigest()==PIN
 raw=old
 if a.experimental_coldclear:
  from atlas_hid_coldclear_experiment import coldclear,patch_test_c_pin
  raw=coldclear(raw)
 arm=a.arm_root.resolve();gcc=arm/'bin/arm-linux-gnueabihf-gcc-14';qemu=arm/'bin/qemu-arm'
 env={**os.environ,'LD_LIBRARY_PATH':str(arm/'lib/x86_64-linux-gnu')}
 common=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffunction-sections','-fdata-sections']
 sw=ROOT/'Software/tools'
 src=['atlas_hid_sessiond.c','atlas_protected_hid_session.c','atlas_protected_hid_linux.c','atlas_atb2_loader.c','atlas_atb2_protected_loader.c','atlas_hps_device_client.c','atlas_file_admin_client.c','atlas_hid_client.c','atlas_linux_keyboard.c','atlas_keyboard_input.c','atlas_linux_protected_mouse.c','atlas_protected_mouse_input.c']
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=d/'image.rom16le';rom.write_bytes(raw);altered=d/'altered.rom16le';altered.write_bytes(raw[:1]+bytes([raw[1]^1])+raw[2:])
  short=d/'short.rom16le';short.write_bytes(raw[:-2]);long=d/'long.rom16le';long.write_bytes(raw+b'\0');link=d/'link.rom16le';link.symlink_to(rom)
  pins=['11'*16,'22'*32,'33'*32];keyboard='/dev/input/event1';mouse='/dev/input/event2'
  args=[str(rom),*pins,keyboard,mouse]
  cases=[
   ('valid-check',['--check',*args],0,'CHECK PASS'),
   ('keyboard-only',['--check',*args[:-1]],0,'CHECK PASS'),
   ('symlink',['--check',str(link),*args[1:]],2,'ROM rejected'),
   ('wrong-sha',['--check',str(altered),*args[1:]],2,'ROM rejected'),
   ('short',['--check',str(short),*args[1:]],2,'ROM rejected'),
   ('long',['--check',str(long),*args[1:]],2,'ROM rejected'),
   ('directory',['--check',str(d),*args[1:]],2,'ROM rejected'),
   ('zero-boot',['--check',str(rom),'00'*16,*pins[1:],keyboard,mouse],2,'pin rejected'),
   ('bad-map',['--check',str(rom),*pins[:2],'zz'*32,keyboard,mouse],2,'pin rejected'),
   ('short-bitstream',['--check',str(rom),pins[0],'22'*31,pins[2],keyboard,mouse],2,'pin rejected'),
   ('duplicate',['--check',*args[:-1],keyboard],2,'selection rejected'),
   ('aliased',['--check',*args[:-1],'/dev/input/event01'],2,'selection rejected'),
   ('unsafe-path',['--check',*args[:-2],'/dev/null'],2,'selection rejected'),
   ('extra',['--check',*args,'extra'],2,'usage'),
   ('no-mode',args,2,'usage')]
  sources=[str(sw/s) for s in src]
  if a.experimental_coldclear:
   prev=d/'previous-exact.rom16le';prev.write_bytes(old)
   cases.append(('old-exact-marker-only',['--check',str(prev),*args[1:]],2,'ROM rejected'))
   copy=d/'atlas_hid_sessiond.c';copy.write_text(patch_test_c_pin((sw/src[0]).read_text()));sources[0]=str(copy)
   common+=['-I'+str(sw)]
  for enable in (0,1):
   host=d/'pc';target=d/'arm'
   subprocess.run(['cc',*common,f'-DATLAS_HID_TARGET_ENABLE={enable}','-fsanitize=undefined','-fno-sanitize-recover=all',*sources,'-Wl,--gc-sections','-lcrypto','-o',str(host)],check=True)
   subprocess.run([str(gcc),'--sysroot='+str(arm.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*common,f'-DATLAS_HID_TARGET_ENABLE={enable}','-I'+str(arm/'include'),'-I'+str(arm/'include/arm-linux-gnueabihf'),*sources,'-Wl,--gc-sections','-L'+str(arm/'lib/arm-linux-gnueabihf'),'-Wl,-rpath-link,'+str(arm/'lib/arm-linux-gnueabihf'),'-lcrypto','-o',str(target)],env=env,check=True)
   targets=[[str(host)],[str(qemu),'-cpu','cortex-a9','-L',str(arm/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(arm/'lib/arm-linux-gnueabihf'),str(target)]]
   extra=[('invalid-fd',['--run','-1',*args],2,'fd rejected'),('stdlib-fd',['--run','1',*args],2,'fd rejected')]
   extra.append(('target-disabled' if not enable else 'nonexistent-fd',['--run','999999',*args],3,'target disabled' if not enable else 'fd rejected'))
   for name,c,code,find in cases+extra:
    outputs=[]
    for prefix in targets:
     r=subprocess.run(prefix+c,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,timeout=10)
     assert r.returncode==code and find.lower() in r.stdout.lower(),(enable,name,r.returncode,r.stdout)
     outputs.append(r.stdout)
    assert outputs[0]==outputs[1],(name,outputs)
   print(f'PASS {len(cases+extra)} PC UBSan/ARM CLI cases; target-enable={enable}, no actual device accessed',flush=True)
if __name__=='__main__':main()

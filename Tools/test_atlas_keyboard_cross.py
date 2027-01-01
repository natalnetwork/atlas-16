#!/usr/bin/env python3
"""Typed keyboard and relative pointer projection/explicit input node checks on PC and ARM QEMU."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--arm-root',type=Path,default=ROOT.parent/'toolchain/arm-cross/usr');a=p.parse_args();arm=a.arm_root.resolve();gcc=arm/'bin/arm-linux-gnueabihf-gcc-14';qemu=arm/'bin/qemu-arm';env={**os.environ,'LD_LIBRARY_PATH':str(arm/'lib/x86_64-linux-gnu')+(os.pathsep+os.environ['LD_LIBRARY_PATH'] if os.environ.get('LD_LIBRARY_PATH') else '')}
 flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic'];src=ROOT/'Software/tools'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for names in [('atlas_keyboard_input.c','test_atlas_keyboard_input.c'),('atlas_keyboard_input.c','atlas_linux_keyboard.c','test_atlas_linux_keyboard.c'),('atlas_protected_mouse_input.c','test_atlas_protected_mouse_input.c'),('atlas_protected_mouse_input.c','atlas_linux_protected_mouse.c','test_atlas_linux_protected_mouse.c')]:
   args=[str(src/n) for n in names];h=d/'host';t=d/'arm';subprocess.run(['cc',*flags,*args,'-o',str(h)],check=True)
   subprocess.run([str(gcc),'-static','-mcpu=cortex-a9','-mfloat-abi=hard',*flags,*args,'-o',str(t)],env=env,check=True)
   x=subprocess.check_output([str(h)],text=True,timeout=60);y=subprocess.check_output([str(qemu),'-cpu','cortex-a9',str(t)],env=env,text=True,timeout=60);assert x==y;print(x.strip(),'[host = ARM/QEMU]')
if __name__=='__main__':main()

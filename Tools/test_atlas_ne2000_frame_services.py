#!/usr/bin/env python3
"""Compile/run exact offline portable C runner/lane/frame fixtures."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cc',default='gcc');p.add_argument('--sanitize',action='store_true');p.add_argument('--qemu-arm',help='run statically cross-compiled Cortex-A9 hard-float fixtures under this qemu-arm');a=p.parse_args()
    if a.qemu_arm and a.sanitize:p.error('choose native sanitizers or ARM QEMU, not both')
    sources=[ROOT/'Software/tools'/f'atlas_ne2000_{name}.c' for name in ('host_driver','packet_runner','lane_service','frame_service','offline_loop','bus_guard')]
    flags=['-std=c11','-Wall','-Wextra','-Werror']+(['-g','-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if a.sanitize else ['-O2'])
    if a.qemu_arm:flags+=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','-static']
    env=os.environ.copy()
    if a.sanitize:env['ASAN_OPTIONS']='detect_leaks=0'
    with tempfile.TemporaryDirectory(prefix='atlas-ne-frames-') as tmp:
        for name in ('host_driver','packet_runner','lane_service','frame_rx','frame_tx','offline_loop','bus_guard'):
            out=Path(tmp)/name
            subprocess.run([a.cc,*flags,'-I',str(ROOT/'Software/tools'),str(ROOT/'Tools'/f'test_atlas_ne2000_{name}.c'),*map(str,sources),'-o',str(out)],check=True)
            runner=[a.qemu_arm,'-cpu','cortex-a9'] if a.qemu_arm else []
            subprocess.run([*runner,str(out)],check=True,env=env)
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Check malformed ARM CLI requests using QEMU user mode only.
Valid device names must be tested in a separate synthetic system VM."""
import argparse
from pathlib import Path
import subprocess
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('fragment',type=Path);p.add_argument('qemu_arm',type=Path);a=p.parse_args()
    root=a.fragment.resolve();exe=root/'libexec/atlas/media-preflight'
    symbols=subprocess.check_output(['readelf','-Ws',str(exe)],text=True)
    assert 'atlas_vfat_staged_rw_' not in symbols and 'atlas_vfat_attach_target_' not in symbols, 'read-only CLI contains a dormant attach/RW candidate'
    cmd=[str(a.qemu_arm.resolve()),'-cpu','cortex-a9','-L',str(root),str(exe)]
    cases=[[],['--help'],['--verify-only'],['--write','vda','254','0','1','15000'],
           ['--verify-only','../vda','254','0','1','15000'],['--verify-only','/dev/vda','254','0','1','15000'],
           ['--verify-only','vda','-1','0','1','15000'],['--verify-only','vda','254','4294967296','1','15000'],
           ['--verify-only','vda','254','0','0','15000'],['--verify-only','vda','254','0','1','301000'],
           ['--verify-only','vda','254','0','1','0'],['--verify-only','vda','254','0','1','15000','extra'],
           ['--provisional-ro','.','254','0','1','15000'],
           ['--list','vda','254','0','1','15000'],
           ['--list','vda','254','0','1','15000','../*'],
           ['--list','vda','254','0','1','15000','A B'],
           ['--list','vda','254','0','1','15000','x'*21],
           ['--capture-info','vda','254','0','1','15000'],
           ['--capture-info','vda','254','0','1','15000','*.BAS'],
           ['--capture-info','vda','254','0','1','15000','../A.BAS']]
    for args in cases:
        r=subprocess.run(cmd+args,capture_output=True,text=True,timeout=10)
        assert r.returncode==2 and 'Usage:' in r.stderr,(args,r.returncode,r.stdout,r.stderr)
        assert 'device scope' not in r.stdout.lower()
    print(f'PASS {len(cases)} invalid ARM requests rejected before any device selection')
if __name__=='__main__':main()

"""Build a source-only NE2000 host library, without MMIO, network or board deployment.

The explicit ten production translation units form the testable library;
no test main, fixture provider, hardware address, boot tool or installer
is packaged. Build a new output, never overwrite an existing archive.
"""
import argparse
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from ne2000_host_test_target import ARM_FLAGS

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    'atlas_ne2000_authority_monitor', 'atlas_ne2000_authority_observer',
    'atlas_ne2000_bulk_service', 'atlas_ne2000_bus_guard',
    'atlas_ne2000_frame_service', 'atlas_ne2000_host_driver',
    'atlas_ne2000_lane_service', 'atlas_ne2000_lifetime',
    'atlas_ne2000_offline_loop', 'atlas_ne2000_packet_runner',
)


def verify_arm_object(path):
    data = path.read_bytes()
    if (len(data) < 52 or data[:7] != b'\x7fELF\x01\x01\x01' or
            struct.unpack_from('<HHI', data, 16) != (1, 40, 1) or
            struct.unpack_from('<I', data, 36)[0] & 0xFF000000 != 0x05000000):
        raise ValueError(f'{path.name}: expected ARMv7 EABI5 relocatable object')


def build(cc, ar, target, output):
    output = Path(output).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(f'output already exists: {output}')
    with tempfile.TemporaryDirectory(prefix='.atlas-ne-host-',dir=output.parent) as work:
        d = Path(work)
        flags = ['-std=c11','-O2','-Wall','-Wextra','-Werror','-fno-common',
                 f'-ffile-prefix-map={ROOT}=.']
        if target == 'armv7':
            flags += list(ARM_FLAGS[1:])
        objects = []
        for name in SOURCES:
            src = ROOT/'Software/tools'/f'{name}.c'
            obj = d/f'{name}.o'
            subprocess.run([cc,*flags,'-c',str(src),'-o',str(obj)],check=True)
            if target == 'armv7':
                verify_arm_object(obj)
            objects.append(obj)
        archive = d/'host.a'
        subprocess.run([ar,'rcsD',str(archive),*map(str,objects)],check=True)
        members = subprocess.check_output([ar,'t',str(archive)],text=True).splitlines()
        if members != [p.name for p in objects]:
            raise ValueError('archive member inventory mismatch')
        # Create output atomically without replacing any file. This
        # build artifact cannot be mistaken for a board deployment.
        os.link(archive,output)
        digest=hashlib.sha256(output.read_bytes()).hexdigest()
        print(f'PASS {target} source-only archive: {len(members)} members, SHA256 {digest}')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cc',required=True)
    p.add_argument('--ar',required=True)
    p.add_argument('--target',choices=('native','armv7'),required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    build(a.cc,a.ar,a.target,a.output)


if __name__=='__main__':main()

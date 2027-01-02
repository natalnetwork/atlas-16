#!/usr/bin/env python3
"""Exact linked token evidence; candidate is not a physical authorization."""
import argparse,shutil,tempfile
from pathlib import Path
from build_atlas_r12_aperture_preflight import verify_kernel_payload,TOKEN_PATH

def main():
 p=argparse.ArgumentParser();p.add_argument('build',type=Path);p.add_argument('source',type=Path);p.add_argument('lz4',type=Path);a=p.parse_args()
 header=(a.source/TOKEN_PATH).read_bytes()
 verify_kernel_payload(a.build,header,a.lz4)
 def refused(fn):
  try:fn()
  except (ValueError,RuntimeError):return
  else:raise AssertionError('wrong payload admitted')
 refused(lambda:verify_kernel_payload(a.build,b'#define ATLAS_R12_TEST_TOKEN "1234567890ABCDEF"\n',a.lz4))
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for n in ('arch/arm/boot/zImage','arch/arm/boot/Image','arch/arm/boot/compressed/piggy_data','vmlinux'):
   f=d/n;f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(a.build/n,f)
  verify_kernel_payload(d,header,a.lz4)
  for n in ('arch/arm/boot/Image','arch/arm/boot/compressed/piggy_data','vmlinux'):
   f=d/n;raw=bytearray(f.read_bytes())
   if n=='vmlinux':raw[raw.index(b'278A4E6C98B1DF30\0')]^=1
   else:raw[len(raw)//2]^=1
   f.unlink();f.write_bytes(raw)
   refused(lambda:verify_kernel_payload(d,header,a.lz4))
   f.unlink();shutil.copyfile(a.build/n,f)
  bogus=d/'wrong-lz4';bogus.write_bytes(b'x')
  refused(lambda:verify_kernel_payload(d,header,bogus))
 print('PASS exact compressed fixture payload and five rejected mutations')
if __name__=='__main__':main()

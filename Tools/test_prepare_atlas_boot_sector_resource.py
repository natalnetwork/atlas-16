#!/usr/bin/env python3
"""Synthetic QSR encoding only; actual generator rejects missing evidence."""
import hashlib,struct,tempfile
from pathlib import Path
from prepare_atlas_boot_sector_resource import encode_companion,prepare
from atlas_hps_lifetime_map import PORTS

def run():
 q=b'QMR3\x03\x05\x05\0'+struct.pack('<II',0xff200000,0x200000)+b''.join(struct.pack('<IIII',i,off,0xff200000+off,n) for i,_,_,off,n in PORTS)+b'\x11'*32+b'\x22'*32
 expected=b'QSR1\x01\x06\x05\0'+struct.pack('<8I',0xff200000,0x200000,0x9040,0xff209040,64,0x7ff,0x63f,0x1f0)+bytes(8)+hashlib.sha256(q).digest()+q[96:160]
 assert encode_companion(q)==expected
 print('synthetic companion SHA256',hashlib.sha256(expected).hexdigest())
 for pos in (0,5,6,8,12,16,20,24,28,92):
  p=bytearray(q);p[pos]^=1
  try:encode_companion(bytes(p))
  except ValueError:pass
  else:raise AssertionError(pos)
 for p in (q[:-1],q[:96]+bytes(32)+q[128:],q[:128]+bytes(32)):
  try:encode_companion(p)
  except ValueError:pass
  else:raise AssertionError('unsafe synthetic QMR')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);fake=d/'fake';fake.write_bytes(q);out=d/'out'
  try:prepare(fake,fake,fake,fake,fake,out)
  except ValueError:pass
  else:raise AssertionError('synthetic input produced target artifact')
  assert not out.exists()
 print('PASS 13 invalid encodings and fake vendor evidence rejected; no actual QSR artifact created')
if __name__=='__main__':run()

#!/usr/bin/env python3
"""Prove physical AFSM5 boot does not consume an emulator-only stale RAM marker."""
import argparse,hashlib,struct
from pathlib import Path
from hack_ref import Hack
OLD='32f29bd55b1cd037c9b14248fd06665f5ac613c052350cffa9329d64f8c2d4f9'
MARKER_ONLY='7a2ee90a2462482ecc29dd419a48a503e6c63f569d26b4d0990019ade4864b43'
NEW='5198f57db730df8a700f79b8fb3eda2deac31c92f6114fda6e546e4dbeb02a5a'
ENTRY=29681;KEY_POLL=1194;MARKER=14463
class MarkerFixture(Hack):
 def __init__(self,value):super().__init__();self.pc=ENTRY;self.raw=value;self.cleared=False;self.reads=0
 def read(self,a):
  assert a!=MARKER,'physical ROM read emulator-only RAM marker'
  raise AssertionError(f'physical cold text default must not inspect MMIO {a:#x}')
 def write(self,a,v):
  assert a==MARKER and v==0
  self.raw=0;self.cleared=True
def run(raw,value):
 words=struct.unpack('<90112H',raw);m=MarkerFixture(value)
 for steps in range(32):
  if m.pc==KEY_POLL:assert m.cleared and m.raw==0;return steps
  m.step(words[m.pc])
 raise AssertionError('no deterministic TEXT keyboard path')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('old_rom',type=Path);p.add_argument('--red',action='store_true');a=p.parse_args()
 old=a.old_rom.read_bytes();assert hashlib.sha256(old).hexdigest()==OLD
 if a.red:run(old,None);return
 from atlas_45mhz_profile import physical_hid_rom,physical_hid_marker_rom
 from atlas_hid_coldclear_experiment import coldclear,verify
 new=physical_hid_rom(old);assert hashlib.sha256(new).hexdigest()==NEW
 assert [i for i in range(90112) if old[i*2:i*2+2]!=new[i*2:i*2+2]]==[9,ENTRY+1]
 marker=physical_hid_marker_rom(old);assert hashlib.sha256(marker).hexdigest()==MARKER_ONLY
 assert coldclear(marker)==new;verify(marker)
 for value in (None,0,23130,23131,23132,0xffff,0xdead):assert run(new,value)==7
 for bad in (old[:-1],new,old[:3]+bytes([old[3]^1])+old[4:]):
  try:physical_hid_rom(bad)
  except ValueError:pass
  else:raise AssertionError('unapproved ROM accepted')
 print('PASS 7 physical cold-marker values/unknown, 3 wrong images rejected, two-word exact delta, no emulator behavior changed')
if __name__=='__main__':main()

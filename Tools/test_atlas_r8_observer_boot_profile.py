#!/usr/bin/env python3
"""Observer image must be re-pinned, never silently admitted by R5."""
import unittest,hashlib
from pathlib import Path
from atlas_r8_observer_boot_profile import repin
ROOT=Path(__file__).resolve().parents[1]
G=(ROOT/'Software/boot/atlas_isolated_boot_gate.c').read_text()
M=(ROOT/'Software/boot/atlas_isolated_boot_uboot.c').read_text()
H=hashlib.sha256(b'isolated observer test fixture').hexdigest()
class TestRepin(unittest.TestCase):
 def test_exact_changes(self):
  g,m=repin(G,M,7250000,H)
  assert '7250000UL' in g and '7250000UL' in m
  assert H not in g and ','.join('0x'+H[i:i+2] for i in range(0,64,2)) in g
  assert 'ATLAS16/ISOLINUX.DTB' in g and '20766UL' in g
  assert g.replace('7250000UL','7177968UL',1).replace(','.join('0x'+H[i:i+2] for i in range(0,64,2)),','.join('0x'+x for x in ('9d','00','67','26','63','c4','b8','3c','ae','bd','b6','7d','6f','e1','55','25','8c','b6','ba','c5','78','fc','19','be','22','f6','c9','3e','8e','83','07','c2')),1)==G
  assert m.replace('7250000UL','7177968UL',1)==M
 def test_rejects_bad_pins(self):
  for size,h in [(0,H),(0x1f00000,H),(7250000,'bad'),(7250000,'9d00672663c4b83caebdb67d6fe155258cb6bac578fc19be22f6c93e8e8307c2')]:
   with self.subTest(size=size,h=h),self.assertRaises(ValueError):repin(G,M,size,h)
 def test_rejects_drift(self):
  for gate,main in [(G.replace('7177968UL','7UL'),M),(G,M.replace('7177968UL','7UL')),(G+'\n',M),(G,M+'\n')]:
   with self.assertRaises(ValueError):repin(gate,main,7250000,H)
if __name__=='__main__':unittest.main()

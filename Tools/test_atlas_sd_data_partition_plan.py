#!/usr/bin/env python3
"""Prove a proposed post-boot partition layout without accessing any disk."""
import hashlib,struct,sys,unittest
from pathlib import Path
try:
    from atlas_sd_data_partition_plan import plan
except ImportError:
    plan=None
IMAGE=Path(sys.argv[1]);sys.argv=[sys.argv[0]]
BOOT=IMAGE.read_bytes()
TOTAL=243597312
def entry(m,i):return struct.unpack_from('<B3sB3sII',m,446+i*16)
class Test(unittest.TestCase):
    def test_exact_boot_and_nonoverlapping_aligned_data(self):
        self.assertIsNotNone(plan,'missing offline data partition planner')
        m,r=plan(BOOT,TOTAL,512)
        self.assertEqual(len(m),512)
        self.assertEqual(m[:478],BOOT[:478])
        self.assertEqual(m[510:],BOOT[510:512])
        self.assertEqual(entry(m,2)[2:],(0x83,b'\xfe\xff\xff',137216,16777216))
        self.assertEqual(entry(m,3)[2:],(0x0c,b'\xfe\xff\xff',16914432,226682880))
        self.assertFalse(r['physical_access_allowed'])
        self.assertFalse(r['formatting_executed'])
        self.assertEqual(r['boot_prefix_sha256'],hashlib.sha256(BOOT).hexdigest())
        self.assertEqual(r['candidate_mbr_sha256'],hashlib.sha256(m).hexdigest())
        self.assertEqual(r['unallocated_tail_sectors'],0)
        self.assertEqual(r['partitions'][3]['size_bytes'],226682880*512)
    def test_bad_geometry_and_boot_refused(self):
        self.assertIsNotNone(plan)
        for total,sector in ((True,512),(TOTAL,4096),(0,512),(2**32,512),(137216+16777216+2048,512),(TOTAL,0)):
            with self.assertRaises(ValueError):plan(BOOT,total,sector)
        for off in (0,446,451,462,478,494,510,1048576,68157440,len(BOOT)-1):
            b=bytearray(BOOT);b[off]^=1
            with self.assertRaises(ValueError):plan(bytes(b),TOTAL,512)
    def test_rounding_tail(self):
        self.assertIsNotNone(plan)
        m,r=plan(BOOT,TOTAL+123,512)
        self.assertEqual(r['unallocated_tail_sectors'],123)
        self.assertEqual(entry(m,3)[4]+entry(m,3)[5],TOTAL)
if __name__=='__main__':unittest.main()

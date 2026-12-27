"""Independent ATX1 byte-level fixtures; no platform or host I/O."""
import struct
import random
import unittest
try:
    from atlas_program import decode, run, ProgramError
except ImportError:
    decode = run = None
    ProgramError = ValueError

def image(ins, *, entry=0, budget=4096, version=1, header=16, flags=0,
          count=None, magic=b"ATX1"):
    return struct.pack("<4s6H", magic, version, header,
                       len(ins) if count is None else count,
                       entry, budget, flags) + b"".join(struct.pack("<HH", *i) for i in ins)

class ProgramTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(run, "ATX1 reference not implemented")

    def failure(self, data, code):
        with self.assertRaises(ProgramError) as caught:
            run(data)
        self.assertEqual(caught.exception.code, code)
        self.assertFalse(hasattr(caught.exception, "output"))

    def test_exact_format_and_result(self):
        raw = bytes.fromhex("415458310100100002000000020000000100341200000000")
        self.assertEqual(decode(raw).instructions, ((1, 0x1234), (0, 0)))
        self.assertEqual((run(raw).value, run(raw).output, run(raw).steps), (0x1234, b"", 2))

    def test_format_rejections(self):
        base = [(1, 0), (0, 0)]
        cases = [b"", image(base)[:-1], image(base)+b"\x00",
                 image(base,magic=b"ATX2"), image(base,version=2),
                 image(base,header=15), image(base,flags=1), image(base,count=3),
                 image([],count=0), image(base,entry=2),
                 image(base,budget=0), image(base,budget=4097),
                 image([(1,0)]*1021), image(base+[(99,0)]),
                 image(base+[(0,1)]), image(base+[(13,3)]),
                 image(base+[(14,65535)]), image(base+[(15,64)]),
                 image(base+[(16,64)]), image(base+[(17,1)])]
        for case in cases:
            with self.subTest(case=case[:32]):
                self.failure(case, "ATX_FORMAT")

    def test_all_numeric_ops(self):
        pairs = [(5,0xffff,2,1),(6,0,1,0xffff),(7,0x55aa,0xf0f0,0x50a0),
                 (8,0x55aa,0xf0f0,0xf5fa),(9,0x55aa,0xf0f0,0xa55a),
                 (11,33,33,0xffff),(11,33,34,0),(12,0x8000,32767,0xffff),
                 (12,32767,0x8000,0),(12,0xffff,0,0xffff),(12,0,0,0)]
        for op,a,b,want in pairs:
            with self.subTest(op=op,a=a,b=b):
                self.assertEqual(run(image([(1,a),(1,b),(op,0),(0,0)])).value,want)
        self.assertEqual(run(image([(1,0x1234),(10,0),(0,0)])).value,0xedcb)

    def test_numeric_comparisons_against_independent_integer_oracle(self):
        rng=random.Random(16)
        vals=[0,1,32767,32768,65534,65535]+[rng.randrange(65536) for _ in range(32)]
        for a,b in zip(vals, reversed(vals)):
            signed=lambda v: int.from_bytes(v.to_bytes(2,"little"),"little",signed=True)
            expected={5:(a+b)%65536,6:(a-b)%65536,7:a&b,8:a|b,9:a^b,
                      11:65535*(a==b),12:65535*(signed(a)<signed(b))}
            for op,want in expected.items():
                self.assertEqual(run(image([(1,a),(1,b),(op,0),(0,0)])).value,want)
        self.failure(image([(1,1)],budget=1),"ATX_PC")

    def test_stack_local_control_and_output(self):
        # Entry skips an unreachable but valid HALT; output "A\n",
        # then swap, add, store/load and return 9.
        ins=[(0,0),(15,63),(14,4),(1,65535),(1,65),(17,0),
             (1,10),(17,0),(1,4),(3,0),(1,5),(4,0),(2,0),
             (5,0),(16,63),(15,63),(0,0)]
        result=run(image(ins,entry=1))
        self.assertEqual((result.value,result.output,result.steps),(9,b"A\n",15))
        self.assertEqual(run(image(ins,entry=1)),result)
        self.assertEqual(run(image([(15,63),(0,0)])).value,0)

    def test_branch_taken_and_not_taken(self):
        # countdown from 3: each iteration uses local63, then conditionally jumps to HALT.
        ins=[(1,3),(16,63),(15,63),(1,1),(6,0),(3,0),(16,63),
             (14,9),(13,2),(15,63),(0,0)]
        result=run(image(ins))
        self.assertEqual((result.value,result.steps),(0,24))
        self.failure(image(ins,budget=23),"ATX_BUDGET")
        self.assertEqual(run(image(ins,budget=24)),result)

    def test_stack_errors_and_capacity(self):
        for op in [0,2,3,4,5,6,7,8,9,10,11,12,14,16,17]:
            with self.subTest(op=op):
                self.failure(image([(op,0)]),"ATX_STACK")
        self.failure(image([(1,1),(1,2),(0,0)]),"ATX_STACK")
        self.failure(image([(1,1)]*65+[(0,0)]),"ATX_STACK")
        self.failure(image([(1,1)]*64+[(3,0)]),"ATX_STACK")
        self.assertEqual(run(image([(1,1)]*64+[(2,0)]*63+[(0,0)])).value,1)

    def test_boundaries_and_atomic_output(self):
        self.failure(image([(13,0)],budget=4096),"ATX_BUDGET")
        self.failure(image([(1,1)]),"ATX_PC")
        for value in (0,9,13,31,127,256,65535):
            self.failure(image([(1,65),(17,0),(1,value),(17,0),(1,0),(0,0)]),"ATX_OUTPUT")
        good=[(1,65),(17,0)]*256+[(1,0),(0,0)]
        self.assertEqual(run(image(good)).output,b"A"*256)
        self.failure(image([(1,65),(17,0)]*257+[(1,0),(0,0)]),"ATX_OUTPUT")
        self.failure(image([(1,65),(17,0),(2,0)]),"ATX_STACK")
        self.failure(image([(1,65),(17,0),(13,2)],budget=10),"ATX_BUDGET")
        self.failure(image([(1,65),(17,0)]),"ATX_PC")

    def test_maximum_file_and_instruction_target(self):
        raw=image([(13,1019)]+[(1,0)]*1018+[(0,0)])
        self.assertEqual(len(raw),4096)
        self.failure(raw,"ATX_STACK")
        raw=image([(1,0xffff),(13,1019)]+[(1,0)]*1017+[(0,0)])
        self.assertEqual(run(raw).value,0xffff)

if __name__=="__main__":
    unittest.main()

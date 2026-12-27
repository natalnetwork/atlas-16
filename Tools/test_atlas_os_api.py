"""Opt-in ATX2 API: explicit independent outcomes, v1 compatibility."""
import unittest
from test_atlas_program import image
from atlas_program import run, ProgramError

def v2(ins,**kw):return image(ins,version=2,magic=b'ATX2',**kw)
def cases():
    return [
        (v2([(18,1),(0,0)]),0x0100,b''),
        (v2([(18,2),(0,0)]),0x0001,b''),
        (v2([(18,3),(0,0)]),0x0001,b''),
        (v2([(1,65),(18,4),(1,10),(18,4),(1,42),(0,0)]),42,b'A\n'),
        (v2([(18,1),(18,2),(5,0),(0,0)]),257,b''),
        (v2([(1,65),(17,0),(1,66),(18,4),(1,0),(0,0)]),0,b'AB'),
        (v2([(1,65),(18,4)]*256+[(1,0),(0,0)]),0,b'A'*256),
        (v2([(1,42),(0,0)]),42,b''),
    ]
def faults():
    return [
        (image([(18,1),(0,0)]),'ATX_FORMAT'),
        (v2([(1,0),(0,0),(18,0)]),'ATX_FORMAT'),
        (v2([(1,0),(0,0),(18,5)]),'ATX_FORMAT'),
        (v2([(18,65535),(0,0)]),'ATX_FORMAT'),
        (v2([(18,4),(0,0)]),'ATX_STACK'),
        (v2([(1,65),(18,4),(1,127),(18,4),(1,0),(0,0)]),'ATX_OUTPUT'),
        (v2([(1,65),(18,4)]*257+[(1,0),(0,0)]),'ATX_OUTPUT'),
        (v2([(1,1)]*64+[(18,1),(0,0)]),'ATX_STACK'),
        (v2([(18,1),(0,0)],budget=1),'ATX_BUDGET'),
        (v2([(1,65),(18,4),(13,2)],budget=5),'ATX_BUDGET'),
        (image([(1,0),(0,0)],magic=b'ATX2'),'ATX_FORMAT'),
        (image([(1,0),(0,0)],version=2),'ATX_FORMAT'),
    ]
class TestAPI(unittest.TestCase):
    def test_explicit_results(self):
        for raw,value,output in cases():
            r=run(raw,api=True);self.assertEqual((r.value,r.output),(value,output))
    def test_reject(self):
        for raw,code in faults():
            with self.assertRaises(ProgramError) as c:run(raw,api=True)
            self.assertEqual(c.exception.code,code)
    def test_v1_unchanged(self):
        self.assertEqual(run(image([(1,42),(0,0)]),api=True).value,42)
        for raw,_,_ in cases():
            with self.assertRaises(ProgramError) as c:run(raw)
            self.assertEqual(c.exception.code,'ATX_FORMAT')
if __name__=='__main__':unittest.main()

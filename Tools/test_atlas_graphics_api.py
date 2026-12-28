"""Opt-in reference-only graphics batch ABI; no MMIO or display side effects."""
import sys,unittest
from pathlib import Path
from test_atlas_program import image
from atlas_program import run,ProgramError
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_python import compile_source as compile_python
from atlas_basic import compile_source as compile_basic
def v2(ins,**kw):return image(ins,version=2,magic=b'ATX2',**kw)
def push(*items):return [(1,x&65535) for x in items]
HALT=push(42)+[(0,0)]
CLEAR=push(3)+[(18,7)]
RECT=push(-2,100,5,4,224)+[(18,8)]
PRESENT=[(18,9)]
class ReferenceGraphics(unittest.TestCase):
    def test_profile_is_explicit(self):
        raw=v2(CLEAR+RECT+PRESENT+HALT)
        for opts in ({},{'api':True}):
            with self.assertRaises(ProgramError) as c:run(raw,**opts)
            self.assertEqual(c.exception.code,'ATX_FORMAT')
        r=run(raw,api=True,graphics=True)
        self.assertEqual((r.value,r.output,r.graphics),(42,b'',((0,0,854,480,3),(-2,100,5,4,224))))
        with self.assertRaises(ProgramError):run(v2(HALT+[(18,10)]),api=True,graphics=True)
        r=run(v2([(18,1),(18,3),(5,0),(0,0)]),api=True,graphics=True)
        self.assertEqual(r.value,0x0104)
        r=run(v2([(18,5),(18,6),(5,0),(0,0)]),api=True,graphics=True)
        self.assertEqual(r.value,1334)
        self.assertEqual(run(v2([(18,1),(0,0)]),api=True).value,0x0100)
    def test_transaction_and_errors(self):
        cases=[
          (CLEAR+HALT,'ATX_GFX'),(RECT+HALT,'ATX_GFX'),(PRESENT+HALT,'ATX_GFX'),
          (CLEAR+CLEAR+PRESENT+HALT,'ATX_GFX'),(CLEAR+PRESENT+PRESENT+HALT,'ATX_GFX'),
          (CLEAR+PRESENT+RECT+HALT,'ATX_GFX'),(push(256)+[(18,7)]+PRESENT+HALT,'ATX_GFX'),
          (CLEAR+push(0,0,32768,1,0)+[(18,8)]+PRESENT+HALT,'ATX_GFX'),
          (CLEAR+push(0,0,1,1,256)+[(18,8)]+PRESENT+HALT,'ATX_GFX'),
          (CLEAR+RECT*32+PRESENT+HALT,'ATX_GFX'),(CLEAR+[(18,8)]+PRESENT+HALT,'ATX_STACK'),
          (CLEAR+RECT+PRESENT+[(2,0)]+HALT,'ATX_STACK'),
          (CLEAR+RECT+PRESENT+push(200)+[(17,0)]+HALT,'ATX_OUTPUT'),
          (CLEAR+RECT+PRESENT+push(1,2)+[(0,0)],'ATX_STACK'),
          (CLEAR+RECT+PRESENT+[(13,len(CLEAR+RECT+PRESENT))],'ATX_BUDGET'),
        ]
        for ins,code in cases:
            with self.assertRaises(ProgramError) as c:run(v2(ins),api=True,graphics=True)
            self.assertEqual(c.exception.code,code)
        r=run(v2(CLEAR+RECT*31+PRESENT+HALT),api=True,graphics=True)
        self.assertEqual(len(r.graphics),32)
        self.assertEqual(run(v2(HALT),api=True,graphics=True).graphics,())
    def test_equivalent_sdk_bindings(self):
        py='import atlasos\nw=atlasos.gfx_width()\natlasos.gfx_clear(3)\natlasos.fill_rect(-2,100,5,4,224)\natlasos.present()\nexit(w)'
        basic='LET W=GFXWIDTH()\nGFXCLEAR 3\nFILLRECT -2,100,5,4,224\nPRESENT\nEXIT W'
        for f,src in ((compile_python,py),(compile_basic,basic)):
            with self.assertRaises(ValueError):f(src)
            result=run(f(src,graphics=True),api=True,graphics=True)
            self.assertEqual((result.value,result.graphics),(854,((0,0,854,480,3),(-2,100,5,4,224))))
            with self.assertRaises(ProgramError):run(f(src,graphics=True),api=True)
        self.assertEqual(compile_python(py,graphics=True),compile_basic(basic,graphics=True))
        demo_python=compile_python((ROOT/'Software/sdk/GFXDEMO.py').read_text(),graphics=True)
        demo_basic=compile_basic((ROOT/'Software/sdk/GFXDEMO.BAS').read_text(),graphics=True)
        self.assertEqual(demo_python,demo_basic)
        result=run(demo_python,api=True,graphics=True)
        self.assertEqual((result.value,result.output,result.graphics),(42,b'GRAPHICS OK\n',((0,0,854,480,3),(101,100,7,4,224))))
    def test_bad_sdk_syntax(self):
        for s in ['import atlasos\natlasos.gfx_clear()', 'import atlasos\natlasos.present(x=1)',
                  'atlasos.gfx_clear(1)', 'import atlasos\natlasos.fill_rect(1,2,3,4)',
                  'import atlasos\na=atlasos.present()']:
            with self.assertRaises(ValueError):compile_python(s,graphics=True)
        for s in ['GFXCLEAR','PRESENT 1','FILLRECT 1,2,3,4','LET A=PRESENT()']:
            with self.assertRaises(ValueError):compile_basic(s,graphics=True)
if __name__=='__main__':unittest.main()

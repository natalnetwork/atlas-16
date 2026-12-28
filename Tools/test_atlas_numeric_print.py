"""Compiled decimal formatting uses old ATX2 ops and native PUTC only."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/sdk"))
from atlas_basic import compile_source as basic
from atlas_python import compile_source as python
from atlas_c import compile_source as c
from atlas_os_api import AtlasProgram
from atlas_program import run,ProgramError
from test_atlas_control_flow import cw
def success_cases():
    py="import atlasos\nx=32768\nprint(x)\natlasos.print_u16(x)\nexit(42)"
    bas="X=32768\nPRINT X\nPRINTU X\nEXIT 42"
    cs=cw("int x=32768; atlasos_print_int(x); atlasos_print_word(x); return 42;")
    out=b"-32768\n32768\n"
    compiled=[(python(py),42,out),(basic(bas),42,out),(c(cs),42,out)]
    py2="x=65534\nwhile x != 2:\n print(x)\n x=x+1\nexit(42)"
    bas2="X=65534\nWHILE X <> 2\n PRINT X\n X=X+1\nWEND\nEXIT 42"
    c2=cw("int x=65534; while(x!=2){atlasos_print_int(x);x=x+1;}return 42;")
    for compile_,src in ((python,py2),(basic,bas2),(c,c2)):
        compiled.append((compile_(src),42,b"-2\n-1\n0\n1\n"))
    return compiled
class NumericPrint(unittest.TestCase):
    def test_equivalent_languages(self):
        cases=success_cases()
        for a,b,d in (cases[:3],cases[3:]):
            self.assertEqual(a[0],b[0]);self.assertEqual(a[0],d[0])
        for raw,value,output in cases:
            r=run(raw,api=True);self.assertEqual((r.value,r.output),(value,output))
    def test_all_boundary_digits(self):
        numbers=[0,1,9,10,11,99,100,101,999,1000,1001,9999,10000,10001,32767,32768,32769,65534,65535]
        for word in numbers:
            for signed in (False,True):
                p=AtlasProgram();p.push(word);p.console_print_word(signed=signed);p.push(42);p.halt()
                r=run(p.to_bytes(),api=True)
                expect=word-65536 if signed and word>=32768 else word
                self.assertEqual(r.output,f"{expect}\n".encode())
                self.assertLess(r.steps,4096)
    def test_reserved_scratch(self):
        p=AtlasProgram();p.push(0);p.store(63);p.push(1)
        with self.assertRaises(ValueError):p.console_print_word()
        q=AtlasProgram();q.push(1);q.console_print_word()
        q.push(0)
        with self.assertRaises(ValueError):q.store(61)
        # Straight-line old programs still have all 64 user slots.
        self.assertEqual(run(python("\n".join(f"v{i}=0" for i in range(64))+"\nexit(v63)"),api=True).value,0)
    def test_transaction_fault(self):
        raw=basic('X=0\nPRINT 42\nWHILE 1\n X=X+1\nWEND\nEXIT X')
        with self.assertRaises(ProgramError) as err:run(raw,api=True)
        self.assertEqual(err.exception.code,"ATX_BUDGET")
if __name__=="__main__":unittest.main()

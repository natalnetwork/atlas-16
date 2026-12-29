"""Bounded Atlas C source compiles into the existing guest ATX2 ABI."""
import unittest,sys,tempfile,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_c import compile_source
from atlas_python import compile_source as compile_python
from atlas_basic import compile_source as compile_basic
from atlas_program import run,ProgramError
def wrap(body,header='atlasos.h'):
    return f'#include "{header}"\nint main(void) {{\n{body}\n}}\n'
class AtlasC(unittest.TestCase):
    def test_console_same_bytecode(self):
        payload='HELLO ATLAS16\n'
        c=wrap('int result = 41 + atlasos_version();\n'+'\n'.join(f'atlasos_putc({ord(x)});' for x in payload)+'\nreturn result;')
        # Compare instruction paths directly: all three store before print.
        py='import atlasos\nresult=41+atlasos.version()\nprint("HELLO ATLAS16")\nexit(result)'
        basic='LET RESULT=41+OSVERSION()\nPRINT "HELLO ATLAS16"\nEXIT RESULT'
        raw=compile_source(c)
        self.assertEqual(raw,compile_source((ROOT/'Software/sdk/HELLO.c').read_text()))
        self.assertEqual(raw,compile_python(py));self.assertEqual(raw,compile_basic(basic))
        r=run(raw,api=True);self.assertEqual((r.value,r.output),(42,payload.encode()))
    def test_word_expressions_characters(self):
        c=wrap("unsigned int a = 0177777U; int16_t b = -2; uint16_t c = 0x0003; a = a + c + b; atlasos_putc('A'); atlasos_putc('\\n'); return +a;")
        r=run(compile_source(c),api=True)
        self.assertEqual((r.value,r.output),(0,b'A\n'))
        self.assertEqual(run(compile_source(wrap('return atlasos_abi_version()+atlasos_capabilities();')),api=True).value,257)
    def test_multiplication_supported_since_m11b(self):
        for source,expected in [("int x=0; x*=1; return x;",0),("return 1*2;",2)]:
            with self.subTest(source=source):
                self.assertEqual(run(compile_source(wrap(source)),api=True).value,expected)
    def test_graphics_same_bytecode(self):
        payload='GRAPHICS OK\n'
        c=wrap('atlasos_gfx_clear(3); atlasos_fill_rect(101,100,7,4,224); atlasos_present();\n'+'\n'.join(f'atlasos_putc({ord(x)});' for x in payload)+'\nreturn 42;',header='atlasos_graphics_draft.h')
        raw=compile_source(c,graphics=True)
        self.assertEqual(raw,compile_source((ROOT/'Software/sdk/GFXDEMO.c').read_text(),graphics=True))
        self.assertEqual(raw,compile_python((ROOT/'Software/sdk/GFXDEMO.py').read_text(),graphics=True))
        self.assertEqual(raw,compile_basic((ROOT/'Software/sdk/GFXDEMO.BAS').read_text(),graphics=True))
        r=run(raw,api=True,graphics=True)
        self.assertEqual((r.value,r.output,r.graphics),(42,payload.encode(),((0,0,854,480,3),(101,100,7,4,224))))
        self.assertEqual(run(compile_source(wrap('return atlasos_gfx_width()+atlasos_gfx_height();','atlasos_graphics_draft.h'),graphics=True),api=True,graphics=True).value,1334)
        with self.assertRaises(ValueError):compile_source(c)
        with self.assertRaises(ProgramError):run(raw,api=True)
    def test_rejects_unsupported(self):
        cases=['return x;','int *p=0; return 0;','int x[2]; return 0;','int x; return x;',
          'int x=0; int x=1; return x;',
          'return 65536;','return 1.0;','return (int)1;','return main();',
          'return atlasos_version(1);','atlasos_putc(); return 0;','atlasos_putc("A"); return 0;',
          'atlasos_gfx_clear(2); return 0;','return 0; atlasos_putc(1);',
          'for(int x=0;x<2;x++){} return 0;','if(1)return 1; return 0;','return 0; int x=1;',
          'atlasos_putc(65); int a=1; return a;', 'int a=1; return;',
          'atlasos_putc(65);','return atlasos_putc(65);','int _x=0; return _x;',
          '_Alignas(8) int x=1; return x;', 'return 0x10000U;','return 1L;','return \'AB\';']
        for body in cases:
            with self.subTest(body=body),self.assertRaises(ValueError):compile_source(wrap(body))
        for raw in ['#include "/etc/passwd"\nint main(void){return 0;}',
                    '#define X 1\nint main(void){return X;}',
                    'int hidden; int main(void){return 0;}','int f(void){return 1;} int main(void){return 0;}',
                    'int main(int argc){return 0;}','int main(void){return atlasos_version();}',
                    '#include "atlasos.h"\n#include "atlasos.h"\nint main(void){return 0;}']:
            with self.subTest(raw=raw),self.assertRaises(ValueError):compile_source(raw)
        with self.assertRaises(ValueError):compile_source(wrap(''.join(f'int v{i}=0;' for i in range(65))+'return 0;'))
        with self.assertRaises(ValueError):compile_source(wrap('atlasos_putc(65);'*257+'return 0;'))
    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);src=d/'main.c';out=d/'main.atx'
            src.write_text(wrap('return 42;'))
            cmd=[sys.executable,str(ROOT/'Software/sdk/atlas_c.py'),str(src),str(out)]
            subprocess.run(cmd,check=True,capture_output=True)
            original=out.read_bytes()
            src.write_text(wrap('return 43;'))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(out.read_bytes(),original)
if __name__=='__main__':unittest.main()

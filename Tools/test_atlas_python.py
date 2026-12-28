"""AtlasPython dialect source is compiled, not executed on host."""
import unittest,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Software/sdk'))
from atlas_python import compile_source
from atlas_program import run
class DialectTests(unittest.TestCase):
    def test_api(self):
        raw=compile_source('import atlasos\nprint("HELLO ATLAS16")\nx = 41 + atlasos.version()\nexit(x)')
        r=run(raw,api=True)
        self.assertEqual((r.output,r.value),(b'HELLO ATLAS16\n',42))
    def test_abi_caps_and_wrapping(self):
        src='import atlasos\na = atlasos.abi_version()\nb = atlasos.capabilities()\nexit(a + b - 258)'
        self.assertEqual(run(compile_source(src),api=True).value,65535)
        self.assertEqual(run(compile_source('print("OK")'),api=True).value,0)
    def test_unsupported(self):
        for text in ['import os','import atlasos as a','open("x","w")','print(True)','print("Ä")',
                     'x = y','x=65536','exit(0)\nprint("later")','for x in []: pass','x = 2 * 3',
                     'atlasos.version()','print("x",end="")','x = "a"','x = __import__("os")',
                     'exit(1)\nexit(2)','exit(atlasos.version())','import atlasos\nimport atlasos']:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):compile_source(text)
if __name__=='__main__':unittest.main()

"""Atlas BASIC: strictly bounded source -> ATX2, never host BASIC execution."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic import compile_source, BasicError
from atlas_program import run, ProgramError

def cases():
    return [
        ('PRINT "HELLO ATLAS16"\nEXIT 41+OSVERSION()',42,b'HELLO ATLAS16\n'),
        ('rem a comment\nlet X=5\nx=x+1\nExIt x-2',4,b''),
        ('A=ABIVERSION()\nB=CAPABILITIES()\nEXIT A+B-258',65535,b''),
        ('EXIT -(2-(4+1))',3,b''),
        ('EXIT OSABIVER()+OSCAPS()',257,b''),
        ('PRINT "A ""QUOTE""!"\n\' comment',0,b'A "QUOTE"!\n'),
        ('EXIT 65535 + 2 - 3',65534,b''),
        ('',0,b''),
        ('PRINT "'+'A'*255+'"\nEXIT 42',42,b'A'*255+b'\n'),
    ]

class BasicTests(unittest.TestCase):
    def test_examples(self):
        for source,value,output in cases():
            with self.subTest(source=source[:60]):
                r=run(compile_source(source),api=True)
                self.assertEqual((r.value,r.output),(value,output))
    def test_documented_basic_query_names(self):
        self.assertEqual(run(compile_source('EXIT OSABIVER()+OSCAPS()'),api=True).value,257)

    def test_exact_common_api_program(self):
        from atlas_python import compile_source as python
        self.assertEqual(compile_source('PRINT "HELLO ATLAS16"\nRESULT=41+OSVERSION()\nEXIT RESULT'),
                         python('import atlasos\nprint("HELLO ATLAS16")\nresult=41+atlasos.version()\nexit(result)'))
        with self.assertRaises(ProgramError):run(compile_source('EXIT 42'))
    def test_invalid_is_a_diagnostic(self):
        for source in ['PRINT TRUE','PRINT "Ä"','PRINT "unclosed','PRINT "x";','PRINT "x":EXIT 0',
                       'LET X=Y','LET PRINT=1','OSVERSION=1','X=65536','EXIT 1\nEXIT 2',
                       'EXIT OSVERSION(1)','EXIT ABS(1)','EXIT 2*3','X=0xFF','10 PRINT "X"',
                       'FOR I=1 TO 5','OPEN "anything"','X=__import__("os")','EXIT (1+2',
                       'EXIT 1)','EXIT','EXIT 1 +','LET X=','LET 1=2','X=1\x00',
                       'PRINT "'+'A'*256+'"','EXIT '+'('*65+'1'+')'*65,
                       '\n'.join(f'V{i}={i}' for i in range(65)),
                       'REM '+'A'*16381]:
            with self.subTest(source=source[:60]):
                with self.assertRaises(BasicError):compile_source(source)
    def test_cli_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);source=p/'HELLO.BAS';out=p/'HELLO.ATX'
            source.write_text(cases()[0][0],encoding='ascii')
            command=[sys.executable,str(ROOT/'Software/sdk/atlas_basic.py'),str(source),str(out)]
            first=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(first.returncode,0,first.stderr)
            old=out.read_bytes();self.assertEqual(run(old,api=True).value,42)
            source.write_text('EXIT 99')
            self.assertEqual(subprocess.run(command,capture_output=True).returncode,2)
            self.assertEqual(out.read_bytes(),old)
    def test_comments_after_exit_are_inert(self):
        self.assertEqual(run(compile_source('EXIT 7\nREM harmless\n\' another'),api=True).value,7)
    def test_variable_case_and_expression_associativity(self):
        r=run(compile_source('a=20\nLET A=a-3-4\nEXIT A'),api=True)
        self.assertEqual(r.value,13)
if __name__=='__main__':unittest.main()

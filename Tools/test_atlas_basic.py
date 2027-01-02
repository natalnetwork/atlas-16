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
    ]+multiplication_cases()+division_cases()+for_cases()+array_cases()

def multiplication_cases():
    return [
        ('EXIT 2+3*4',14,b''),
        ('EXIT 65535*65535',1,b''),
        ('EXIT 32768*2',0,b''),
        ('EXIT 3*(2*7)',42,b''),
        ('PRINT -6*7\nEXIT 42',42,b'-42\n'),
        ((ROOT/'Software/sdk/COUNT.BAS').read_text(),42,b'0\n1\n2\n30\n4\n'),
    ]

def division_cases():
    return [
        ('EXIT 9 / 2',4,b''),
        ('EXIT -9 / 2',65532,b''),
        ('EXIT 32768 / 65535',32768,b''),
        ('EXIT 32768 MOD 65535',0,b''),
        ('MOD=11\nEXIT MOD MOD 3',2,b''),
        ('EXIT 14 / (5 MOD 3)',7,b''),
        ('IF 1 THEN\nEXIT 42\nENDIF\nEXIT 0',42,b''),
        ((ROOT/'Software/sdk/DIVDEMO.BAS').read_text(),42,b'4\n-4\n9\n'),
        ((ROOT/'Software/sdk/MOD.BAS').read_text(),42,b'1\n-1\n1\n4\n6\n'),
    ]

def division_fault_cases():
    return [((ROOT/'Software/sdk'/name).read_text()) for name in ('DIVZERO.BAS','MODERR.BAS')]+[
        'A=0\nPRINT "Withheld"\nEXIT 5+3 MOD A','EXIT (1+2)*(4/(5-5))']

def for_cases():
    return [
        ('FOR A=1 TO 3\nPRINT A\nNEXT A\nEXIT A',3,b'1\n2\n3\n'),
        ('FOR A=4 TO 2\nPRINT A\nNEXT A\nEXIT A',4,b''),
        ('FOR A=2 TO 4 STEP -1\nPRINT A\nNEXT A\nEXIT A',2,b''),
        ('FOR A=32766 TO 32767 STEP 2\nPRINT A\nNEXT A\nEXIT A',32766,b'32766\n'),
        ('FOR A=-32767 TO -32768 STEP -2\nPRINT A\nNEXT A\nEXIT A',32769,b'-32767\n'),
        ('FOR A=32767 TO 32767\nPRINT A\nNEXT A\nEXIT A',32767,b'32767\n'),
        ('FOR A=0 TO -32768 STEP -32768\nPRINT A\nNEXT A\nEXIT A',32768,b'0\n-32768\n'),
        ('FOR A=-32768 TO 32767 STEP 32767\nPRINT A\nNEXT A\nEXIT A',32766,b'-32768\n-1\n32766\n'),
        ('T=4\nS=2\nFOR A=0 TO T STEP S\nPRINT A\nT=0\nS=1\nNEXT A\nEXIT A',4,b'0\n2\n4\n'),
        ('FOR A=2 TO A+2 STEP A\nPRINT A\nNEXT A\nEXIT A',4,b'2\n4\n'),
        ('B=0\nFOR A=1 TO 2\nFOR B=2 TO 0 STEP -2\nPRINT A*10+B\nNEXT B\nNEXT A\nEXIT A',2,b'12\n10\n22\n20\n'),
        ('I=0\nA=0\nWHILE I<2\nFOR A=I TO I+1\nPRINT A\nNEXT A\nI=I+1\nWEND\nEXIT A',2,b'0\n1\n1\n2\n'),
        ('FOR A=1 TO 5\nA=7\nNEXT A\nEXIT A',7,b''),
        ('FOR A=1 TO 5\nPRINT A\nEXIT 7\nNEXT A',7,b'1\n'),
        ((ROOT/'Software/sdk/FORDEMO.BAS').read_text(),5,b'Atlas BASIC\n1\n3\n5\nDONE\n'),
    ]

def for_fault_cases():
    return [(ROOT/'Software/sdk/FORZERO.BAS').read_text(),'S=0\nFOR A=1 TO 2 STEP S\nNEXT A']

def array_cases():
    return [
        ((ROOT/'Software/sdk/ARRAY.BAS').read_text(),55,b'Squares:\n0\n1\n4\n9\n16\n25\nSum:\n55\n'),
        ('DIM A(4)\nA(0)=42\nA(3)=-7\nPRINT A(0)+A(3)\nPRINT A(2)\nEXIT A(0)',42,b'35\n0\n'),
        ('DIM A(32)\nLET A(31)=65535\nA=2\nPRINT A(31)+A\nPRINT A(0)',0,b'1\n0\n'),
        ('DIM A(3)\nDIM B(3)\nB(0)=2\nA(B(0))=17\nPRINT 2+A(B(0))*3\nEXIT A(B(0))',17,b'53\n'),
        ('DIM A(2)\nA(0)=1\nWHILE A(0)<3\nA(0)=A(0)+1\nWEND\nPRINT A(0)',0,b'3\n'),
        ('A=7\nDIM A(1)\nA(0)=42\nPRINT A\nPRINT A(0)',0,b'7\n42\n'),
        ('DIM A(2)\nA(1)=15\nEXIT A(1) / 3',5,b''),
        ('DIM A(2)\nI=1\nA(I)=2+3*4\nEXIT A(I)',14,b''),
        ('DIM A(32)\nS=0\nFOR I=0 TO 31\nA(I)=I\nS=S+A(I)\nNEXT I\nEXIT S',496,b''),
        ('DIM A(1)\nI=0\nA(I)=42\nEXIT 3+A(I)',45,b''),
    ]

def array_fault_cases():
    return [(ROOT/'Software/sdk/ARRERR.BAS').read_text(),
        'DIM A(1)\nPRINT 42\nA(-1)=7',
        'DIM A(1)\nPRINT 42\nPRINT A(65535)',
        'DIM A(1)\nPRINT 42\nEXIT 9+A(1)',
        'DIM A(1)\nPRINT 42\nA(0)=1/0',
        'DIM A(32)\nPRINT 42\nPRINT A(32)',
        'DIM A(3)\nI=32768\nEXIT A(I)',
        'DIM A(3)\nI=3\nPRINT 42\nA(I)=7']

class BasicTests(unittest.TestCase):
    def test_previous_scalar_programs_byte_identical(self):
        from atlas_basic_06 import compile_source as old
        for source in [s for s,_,_ in cases() if 'DIM' not in s]+division_fault_cases()+for_fault_cases():
            with self.subTest(source=source[:60]):
                self.assertEqual(compile_source(source),old(source))

    def test_compiled_arrays(self):
        for source,value,output in array_cases():
            with self.subTest(source=source[:60]):
                r=run(compile_source(source),api=True)
                self.assertEqual((r.value,r.output),(value,output))
        for source in array_fault_cases():
            with self.subTest(source=source):
                with self.assertRaises(ProgramError):run(compile_source(source),api=True)
        for source in ('DIM A(0)','DIM A(33)','DIM A(-1)','I=2\nDIM A(I)',
                       'DIM A(2)\nDIM A(3)','DIM AA(2)','PRINT A(0)','A(0)=7',
                       'IF 1 THEN\nDIM A(2)\nENDIF','DIM A(32)\nDIM B(32)\nC=1',
                       'I=5 MOD 3\nDIM A(32)\nDIM B(22)\nEXIT I'):
            with self.subTest(source=source):
                with self.assertRaises(BasicError):compile_source(source)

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
                       'EXIT OSVERSION(1)','EXIT ABS(1)','EXIT 2*','X=0xFF','10 PRINT "X"',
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
    def test_word_multiplication(self):
        import random
        rng=random.Random(1603)
        for _ in range(256):
            a,b=(rng.randrange(65536) for _ in range(2))
            r=run(compile_source(f'EXIT {a}*{b}'),api=True)
            self.assertEqual(r.value,a*b&0xffff)
            self.assertLess(r.steps,360)
        for a,b in [(0,65535),(1,65535),(32768,2),(65535,65535),(123,456),(32767,32767)]:
            with self.subTest(a=a,b=b):
                r=run(compile_source(f'A={a}\nB={b}\nEXIT A*B'),api=True)
                self.assertEqual(r.value,a*b&0xffff)
        for expression,target in [('2+3*4',14),('(2+3)*4',20),('3*-2',65530),('3*(2*7)',42),('2*3*7',42),('9-2*3',3)]:
            with self.subTest(expression=expression):
                self.assertEqual(run(compile_source('EXIT '+expression),api=True).value,target)
    def test_multiply_literal_optimization_preserves_value_and_saves_steps(self):
        self.assertLessEqual(run(compile_source("EXIT 6*7"),api=True).steps,2)
        cases=[('EXIT 123*456',56088),('EXIT 3*(2*7)',42),
               ('A=7\nEXIT A*6',42),('A=7\nEXIT A*0',0),
               ('A=42\nEXIT A*1',42),('A=8192\nEXIT A*8',0),
               ('A=65535\nEXIT A*65535',1),('A=7\nEXIT (A+1)*5',40),
               ('A=7\nEXIT 2+A*6',44),('A=7\nEXIT (A*6)*2',84)]
        for source,wanted in cases:
            with self.subTest(source=source):
                slow=run(compile_source(source,optimize_mul=False),api=True)
                fast=run(compile_source(source),api=True)
                self.assertEqual((slow.value,slow.output),(wanted,b''))
                self.assertEqual((fast.value,fast.output),(wanted,b''))
                self.assertLess(fast.steps,slow.steps)
        source='A=7\nB=6\nEXIT A*B'
        self.assertEqual(compile_source(source),compile_source(source,optimize_mul=False))
        import random
        rng=random.Random(1604)
        for _ in range(256):
            a,b=(rng.randrange(65536) for _ in range(2))
            source=f'A={a}\nEXIT A*{b}'
            slow=run(compile_source(source,optimize_mul=False),api=True)
            fast=run(compile_source(source),api=True)
            self.assertEqual((fast.value,slow.value),(a*b&65535,a*b&65535))
            self.assertLess(fast.steps,slow.steps)
            source=f'A={a}\nB={b}\nEXIT A*B'
            self.assertEqual(run(compile_source(source),api=True).value,a*b&65535)
        # Existing branch targets, numeric print and zero operand semantics.
        source=(ROOT/'Software/sdk/COUNT.BAS').read_text()
        slow=run(compile_source(source,optimize_mul=False),api=True)
        fast=run(compile_source(source),api=True)
        self.assertEqual((fast.value,fast.output),(slow.value,slow.output))
        self.assertLess(fast.steps,slow.steps)
    def test_optimizer_never_erases_branch_target(self):
        from atlas_basic import BatchProgram
        p=BatchProgram()
        p.push(6);p.jump(3);p.push(99);p.push(7);p.mul();p.halt()
        self.assertEqual(run(p.to_bytes(),api=True).value,42)
    def test_batch_cli_optimization_switch(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);source=p/'MUL.BAS';source.write_text('EXIT 6*7')
            command=[sys.executable,str(ROOT/'Software/sdk/atlas_basic.py'),str(source)]
            old=p/'OLD.ATX';fast=p/'FAST.ATX'
            self.assertEqual(subprocess.run(command+[str(old),'--no-optimize-mul'],capture_output=True).returncode,0)
            self.assertEqual(subprocess.run(command+[str(fast)],capture_output=True).returncode,0)
            self.assertEqual(old.read_bytes(),compile_source('EXIT 6*7',optimize_mul=False))
            self.assertEqual(fast.read_bytes(),compile_source('EXIT 6*7'))
            self.assertEqual(subprocess.run(command+[str(p/'APP.ATX'),'--app','--no-optimize-mul'],capture_output=True).returncode,2)
    def test_multiply_reserved_slots_do_not_alias_print_or_user(self):
        source='\n'.join(f'V{i}={i}' for i in range(57))
        r=run(compile_source(source+'\nPRINT 6*7\nEXIT V56'),api=True)
        self.assertEqual((r.value,r.output),(56,b'42\n'))
        with self.assertRaisesRegex(BasicError,'local variable capacity'):
            compile_source(source+'\nV57=1\nEXIT V57*V56')
        self.assertEqual(run(compile_source(source+'\nV57=1\nEXIT V57'),api=True).value,1)
    def test_count_example_compiles_and_runs(self):
        source=(ROOT/'Software/sdk/COUNT.BAS').read_text()
        r=run(compile_source(source),api=True)
        self.assertEqual((r.value,r.output),(42,b'0\n1\n2\n30\n4\n'))
    def test_signed_division_and_modulo(self):
        from random import Random
        self.assertEqual(run(compile_source('EXIT 9 / 2'),api=True).value,4)
        rng=Random(1605)
        pairs=[(0,1),(32768,65535),(32768,1),(32768,32768),(32767,32768),
               (65535,3),(7,65533),(65529,3),(32767,1),(65535,65535)]
        pairs += [(rng.randrange(65536),rng.randrange(1,65536)) for _ in range(128)]
        signed=lambda x:x if x<32768 else x-65536
        for a,b in pairs:
            x,y=signed(a),signed(b)
            q=(abs(x)//abs(y))*(-1 if (x<0)!=(y<0) else 1)
            rem=x-q*y
            for op,want in (('/',q),('MOD',rem)):
                source=f'A={a}\nB={b}\nEXIT A {op} B'
                r=run(compile_source(source),api=True)
                self.assertEqual(r.value,want&65535,(source,q,rem))
                self.assertLess(r.steps,1000)
        for source,wanted in [('EXIT 20 / 3 / 2',3),('EXIT 2 + 10 MOD 4',4),
                              ('EXIT 10 MOD 4*3',6),('EXIT 14 / (5 MOD 3)',7),
                              ('EXIT 2 + (9 / 2) * 10',42)]:
            self.assertEqual(run(compile_source(source),api=True).value,wanted,source)
    def test_division_and_mod_errors_are_transactional(self):
        for source in ('PRINT "Withheld"\nEXIT 9 / 0', 'A=0\nEXIT 5+3 MOD A',
                       'EXIT (1+2)*(4/(5-5))'):
            with self.assertRaises(ProgramError) as cm:
                run(compile_source(source),api=True)
            self.assertEqual(cm.exception.code,'ATX_STACK')
        for source in ('EXIT 1 /', 'EXIT 2 MOD', 'EXIT 7MOD 3', 'EXIT 7 MOD3', 'EXIT 7 MOD(3)'):
            with self.assertRaises(BasicError):compile_source(source)
    def test_mod_is_contextual_and_requires_separators(self):
        for source,wanted in [('MOD=11\nEXIT MOD MOD 3',2),('MOD=2\nEXIT MOD + 1',3),('EXIT 7\tMoD\t3',1),('EXIT 7 MOD (3)',1)]:
            self.assertEqual(run(compile_source(source),api=True).value,wanted)
        source='\n'.join(f'V{i}={i}' for i in range(63))+'\nMOD=1\nEXIT MOD + 2'
        self.assertEqual(run(compile_source(source),api=True).value,3)
    def test_division_local_slot_scope(self):
        prefix='\n'.join(f'V{i}={i}' for i in range(54))
        r=run(compile_source(prefix+'\nPRINT 84 / 2\nEXIT V53'),api=True)
        self.assertEqual((r.value,r.output),(53,b'42\n'))
        with self.assertRaisesRegex(BasicError,'local variable capacity'):
            compile_source(prefix+'\nV54=1\nEXIT V54 / 2')
        self.assertEqual(run(compile_source(prefix+'\nV54=1\nEXIT V54*2'),api=True).value,2)
    def test_conditional_exit_and_existing_examples(self):
        for source,value,out in [('IF 1 THEN\nEXIT 42\nENDIF\nEXIT 0',42,b''),
                                 ('IF 0 THEN\nEXIT 42\nENDIF\nEXIT 0',0,b''),
                                 ('A=0\nWHILE A < 3\nA=A+1\nIF A=2 THEN\nEXIT A\nENDIF\nWEND\nEXIT 7',2,b''),
                                 ((ROOT/'Software/sdk/DIVDEMO.BAS').read_text(),42,b'4\n-4\n9\n'),
                                 ((ROOT/'Software/sdk/MOD.BAS').read_text(),42,b'1\n-1\n1\n4\n6\n')]:
            r=run(compile_source(source),api=True)
            self.assertEqual((r.value,r.output),(value,out),source)
    def test_for_loop_frozen_step_and_signed_limits(self):
        cases=for_cases()
        for source,value,out in cases:
            r=run(compile_source(source),api=True)
            self.assertEqual((r.value,r.output),(value,out),source)
    def test_for_loop_reference_and_nested_capacity(self):
        import random
        rng=random.Random(1606)
        for _ in range(128):
            a,b=rng.randrange(-8,9),rng.randrange(-8,9)
            step=rng.choice((-4,-3,-2,-1,1,2,3,4))
            values=list(range(a,b+(1 if step>0 else -1),step))
            wanted=values[-1] if values else a
            source=f'N=0\nFOR A={a} TO {b} STEP {step}\nN=N+1\nNEXT A\nPRINT N\nEXIT A'
            r=run(compile_source(source),api=True)
            self.assertEqual((r.value,r.output),(wanted&65535,f'{len(values)}\n'.encode()),source)
        headers='\n'.join(f'FOR C{i}=1 TO 1' for i in range(4))
        ends='\n'.join(f'NEXT C{i}' for i in reversed(range(4)))
        locals_='\n'.join(f'C{i}=0' for i in range(4))
        self.assertEqual(run(compile_source(locals_+'\n'+headers+'\n'+ends+'\nEXIT C3'),api=True).value,1)
        with self.assertRaisesRegex(BasicError,'FOR nesting limit'):
            compile_source(locals_+'\nC4=0\n'+headers+'\nFOR C4=1 TO 1\nNEXT C4\n'+ends)
        prefix='\n'.join(f'V{i}={i}' for i in range(44))
        source=prefix+'\nFOR A=1 TO 2 STEP 1\nPRINT A*42/2\nNEXT A\nEXIT V43'
        r=run(compile_source(source),api=True)
        self.assertEqual((r.value,r.output),(43,b'21\n42\n'))
        with self.assertRaisesRegex(BasicError,'local variable capacity'):
            compile_source(prefix+'\nV44=1\nFOR A=1 TO 2\nNEXT A')
    def test_for_loop_invalid_and_runtime_zero_are_safe(self):
        for source in ('FOR A=1 TO 3\nNEXT B','FOR A=1 TO 3\nNEXT','FOR A=1 TO 3\nNEXT A X',
                       'FOR A=1 TO 3','FOR A=1 TO 3\nWEND','NEXT A',
                       'FOR A=1TO 3\nNEXT A','FOR A=1 TO3\nNEXT A',
                       'FOR A=1 TO 3 STEP0\nNEXT A'):
            with self.assertRaises(BasicError):compile_source(source)
        with self.assertRaises(ProgramError) as cm:
            run(compile_source((ROOT/'Software/sdk/FORZERO.BAS').read_text()),api=True)
        self.assertEqual(cm.exception.code,'ATX_STACK')
        with self.assertRaises(ProgramError) as cm:
            run(compile_source('S=0\nFOR A=1 TO 2 STEP S\nNEXT A'),api=True)
        self.assertEqual(cm.exception.code,'ATX_STACK')
    def test_comments_after_exit_are_inert(self):
        self.assertEqual(run(compile_source('EXIT 7\nREM harmless\n\' another'),api=True).value,7)
    def test_variable_case_and_expression_associativity(self):
        r=run(compile_source('a=20\nLET A=a-3-4\nEXIT A'),api=True)
        self.assertEqual(r.value,13)
if __name__=='__main__':unittest.main()

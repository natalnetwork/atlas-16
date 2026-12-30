"""Opt-in bounded shared helper bodies; independent expected values."""
import unittest,tempfile,hashlib,struct
from pathlib import Path
from test_atlas_c_m11f import source,cw,success_cases as early_cases,fault_cases as early_faults,Returns
from atlas_c import compile_source
from atlas_program import run,ProgramError
from test_atlas_program_guest import Guarded,check
from build_atlas_os_boot import build_boot
from hackasm import first_pass

def paired_cases():
    # Identical source and input on both lowering strategies.
    h='int step(int n){int r=n;if(n<0){return 0;}if(n>42){return 42;}r=r+2;return r;}'
    return [(n,source(h,f'return step({n})+step({n})+step({n})+step({n});',header=False),v*4,b'') for n,v in [(-7,0),(21,23),(73,42)]]

def success_cases():
    rows=[
      ('int f(int x){return x+1;}','return f(f(40));',42,b''),
      ('int f(int a,int b){return a-b;}','return 20+f(f(50,9),f(30,11));',42,b''),
      ('int g(int x){atlasos_putc(48+x);return x;} int f(int a,int b){return a*10+b;}','return f(g(4),g(2));',42,b'42'),
      ('int f(int x){int a[2]={x,1};a[1]++;return a[0]+a[1];}','int i=0;int n=0;for(i=0;i<4;i++){n=n+f(i+7);}return n;',42,b''),
      ('int f(int x){if(x){return 42;}return 7;}','return f(1)+f(0)-7;',42,b''),
      ('int a(int x){return b(x)+c(x);} int b(int x){return d(x)+1;} int c(int x){return d(x)+2;} int d(int x){return x*2;}','return a(9)+3;',42,b''),
      ('int f(void){int x=41;return x+1;}','f();return f();',42,b''),
      ('int f(int x){if(x){return 7;}return 42;}','return (0&&f(1))+f(0);',42,b''),
      ('int f(int x){atlasos_putc(65+x);return x;}','int i=0;while(i<3){f(i);i++;}return f(2);',2,b'ABCC'),
      ('int f(int x){int i=0;for(i=0;i<5;i++){if(i==x){return i+40;}}return 0;}','return f(2);',42,b''),
      ('int f(int x){return 84/x;}','return f(2)+f(4)-21;',42,b''),
      ('int f(int x){int a[16]={x};return a[0];}','return f(10)+f(11)+f(12)+f(9);',42,b''),
      ('int a(int x){return b(x);} int b(int x){return c(x);} int c(int x){return d(x);} int d(int x){return e(x);} int e(int x){return f(x);} int f(int x){return g(x);} int g(int x){return h(x);} int h(int x){return x;}','return a(42);',42,b''),
    ]
    return [(source(h,b),v,o) for h,b,v,o in rows]+early_cases()+[((Path(__file__).resolve().parents[1]/'Software/sdk/CSHARE.c').read_text(),42,b'Geteilte Funktion: 42\n')]

def fault_cases():
    return early_faults()+[
       source('int f(int x){return 42/x;}','atlasos_print_text("HIDDEN");return f(1)+f(0);'),
       source('int f(int n){atlasos_print_text("ABCDEFGHIJKLMNOPQRSTUVWXYZ");return n;}','int i=0;for(i=0;i<12;i++){f(i);}return 42;'),
    ]

def corrupted_return_case():
    raw=bytearray(compile_source(source('int f(int x){return x;}','atlasos_print_text("HIDDEN");return f(42);'),shared_calls=True))
    ops=list(struct.iter_unpack('<HH',raw[16:]))
    hits=[i for i in range(len(ops)-2) if ops[i]==(1,1) and ops[i+1][0]==16 and ops[i+2][0]==13]
    assert len(hits)==1
    struct.pack_into('<H',raw,16+4*hits[0]+2,0)
    return bytes(raw)

class Shared(unittest.TestCase):
    def test_reference(self):
        for s,v,o in success_cases():
            with self.subTest(s=s):
                result=run(compile_source(s,shared_calls=True),api=True)
                self.assertEqual((result.value,result.output),(v,o))
    def test_pairs(self):
        for _,s,v,o in paired_cases():
            standard=compile_source(s);shared=compile_source(s,shared_calls=True)
            self.assertLess(len(shared),len(standard))
            for raw in (standard,shared):
                r=run(raw,api=True);self.assertEqual((r.value,r.output),(v,o))
    def test_faults(self):
        for s,code in zip(fault_cases(),('ATX_STACK','ATX_STACK','ATX_BUDGET','ATX_STACK','ATX_STACK','ATX_OUTPUT')):
            with self.subTest(s=s),self.assertRaises(ProgramError) as err:run(compile_source(s,shared_calls=True),api=True)
            self.assertEqual(err.exception.code,code)
        with self.assertRaises(ProgramError) as err:run(corrupted_return_case(),api=True)
        self.assertEqual(err.exception.code,'ATX_STACK')
    def test_reject(self):
        for h,b in [
            ('int f(int x){return f(x);}','return f(1);'),
            ('int f(int x){return g(x);}int g(int x){return f(x);}','return f(1);'),
            ('int f(int x){if(0){return f(x);}return x;}','return f(42);'),
            ('int f(int x){return x;}','return 42;'),
            ('int f(int x){if(x){return x;}}','return f(1);'),
            ('int f(int x){return x;}','return f(1,2);'),
            ('int f(int x){return unknown;}','return f(1);'),
            ('int f(int x){int a[16]={1};int b[16]={2};int c[16]={3};int d[16]={4};return x;}','return f(1);'),
            ('int f(int x){if(x){return 1;}else{return 2;}return 3;}','return f(1);'),
        ]:
            with self.subTest(h=h,b=b),self.assertRaises(ValueError):compile_source(source(h,b),shared_calls=True)
    def test_repeated_frame_capacity(self):
        src=source('int f(int x){int a[16]={x};return a[0];}','return f(10)+f(11)+f(12)+f(9);')
        with self.assertRaises(ValueError):compile_source(src)
        self.assertEqual(run(compile_source(src,shared_calls=True),api=True).value,42)
    def test_mutations(self):
        compiler=(Path(__file__).resolve().parents[1]/'Software/sdk/atlas_c.py').read_text()
        mutants=[
            ("for i in reversed(range(len(params))):p.store(frame['base']+i)","for i in range(len(params)):p.store(frame['base']+i)"),
            ("p.push(site);p.store(frame['ret'])","p.push(1);p.store(frame['ret'])"),
            ("p.jump(continuation);p.patch(other)","p.jump(0);p.patch(other)"),
            ("if name not in shared_frames:","if True:"),
            ("visit('main',())","reachable.update(functions)"),
            ("p.patch(main_done)","p.patch(main_done,0)"),
        ]
        for old,new in mutants:
            self.assertEqual(compiler.count(old),1)
            ns={'__name__':'atlas_c_mutant'}
            exec(compile(compiler.replace(old,new,1),'<test mutation>','exec'),ns)
            if old=="visit('main',())":
                try:ns['compile_source'](source('int f(int x){return g(x);}int g(int x){return f(x);}','return f(1);'),shared_calls=True)
                except ValueError:self.fail('recursion-check mutant still rejected the recursive source')
                continue
            caught=False
            for src,v,out in success_cases():
                try:
                    r=run(ns['compile_source'](src,shared_calls=True),api=True)
                    if (r.value,r.output)!=(v,out):caught=True;break
                except ValueError:caught=True;break
            self.assertTrue(caught,old)
    def test_legacy(self):
        Returns().test_legacy_bytes()
        previous=[s for s,_,_ in early_cases()]+early_faults()
        self.assertEqual(hashlib.sha256(b''.join(compile_source(s) for s in previous)).hexdigest(),'4b57f1206586df99e3cbe489bcdc4c1f562d35ac03a5c42df2b8eec7b820b881')
        for s in previous:
            self.assertEqual(compile_source(s),compile_source(s,shared_calls=False))
    def test_actual_guest(self):
        with tempfile.TemporaryDirectory() as d:
            build_boot(d,program=True,api=True);base=Path(d)
            words=[int(line,16) for line in (base/'atlas_boot.hex').read_text().splitlines()]
            labels=first_pass((base/'atlas_boot.asm').read_text().splitlines());m=Guarded()
            for s in [x[0] for x in success_cases()]+fault_cases()+[cw('return 42;')]:
                check(m,words,labels,compile_source(s,shared_calls=True),api=True)
            check(m,words,labels,corrupted_return_case(),api=True)
if __name__=='__main__':unittest.main()

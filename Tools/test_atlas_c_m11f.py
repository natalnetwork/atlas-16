"""M11f: early structured value returns with private per-expansion joins."""
import hashlib,random,tempfile,unittest
from pathlib import Path
from test_atlas_c_m11e import source,cw,success_cases as old_success,fault_cases as old_fault
from atlas_c import compile_source
from atlas_program import run,ProgramError
from test_atlas_program_guest import Guarded,check
from build_atlas_os_boot import build_boot
from hackasm import first_pass
ROOT=Path(__file__).resolve().parents[1]

def success_cases():
    rows=[
        ('','if(1){return 42;}return 0;',42,b''),
        ('','if(0){return 0;}return 42;',42,b''),
        ('','if(1){return 42;}else{return 7;}',42,b''),
        ('','if(0){return 7;}else{return 42;}',42,b''),
        ('','if(0){return 7;}else{atlasos_putc(65);}return 42;',42,b'A'),
        ('','if(1){atlasos_putc(65);}else{return 7;}return 42;',42,b'A'),
        ('','if(1){if(0){return 7;}else{return 42;}}else{return 1;}',42,b''),
        ('','int i=0;while(i<5){i++;if(i==3){return i;}}return 9;',3,b''),
        ('','int i=0;for(i=0;i<5;i++){if(i==2){return i+40;}}return 0;',42,b''),
        ('','int i=0;while(i){return 99;}return 42;',42,b''),
        ('','int i=0;for(i=1;i<0;i++){return 99;}return 42;',42,b''),
        ('int f(int x){if(x){return 40;}return 9;}','return 2+f(1);',42,b''),
        ('int f(int x){if(x){return 9;}return 40;}','return 2+f(0);',42,b''),
        ('int f(int x){if(x){return 40;}else{return 9;}}','return 2+f(1);',42,b''),
        ('int f(int x){if(x){return 9;}else{return 40;}}','return 2+f(0);',42,b''),
        ('int f(int x){if(x){return 20;}return 22;}','return f(0)+f(1);',42,b''),
        ('int f(int x){if(x){return 1;}return 0;} int g(int x){if(x){return f(x)+40;}return f(0);}','return 1+g(1);',42,b''),
        ('int f(int x){if(x){return 21;}else{return 0;}} int g(int a,int b){if(a){return a+b;}return 0;}','return g(f(1),f(1));',42,b''),
        ('int f(int x){if(x){atlasos_putc(65);return 21;}atlasos_putc(66);return 42;}','f(1);return f(0);',42,b'AB'),
        ('int f(int x){if(x){return 42;}return 7/0;}','return f(1);',42,b''),
        ('int f(int x){int a[2]={42,3};if(x){return a[0];}return a[2];}','return f(1);',42,b''),
        ('int f(int x){int i=0;for(i=0;i<5;i++){if(i==x){return i;} }return 9;}','int i=0;int t=0;for(i=0;i<4;i++){t+=f(i);}return t;',6,b''),
        ('int f(int x){int i=0;while(i<5){i++;if(i==x){return i+39;}if(i==2){continue;}if(i==4){break;}}return 0;}','return f(3);',42,b''),
        ('int f(int x){int i=0;while(i<5){i++;if(i==x){return 99;}if(i==2){break;}}return 42;}','return f(5);',42,b''),
        ('int f(int x){int i=0;int j=0;for(i=0;i<3;i++){for(j=0;j<3;j++){if(i+j==x){return i*10+j;}}}return 99;}','return f(3);',12,b''),
        ('unsigned f(unsigned x){if(x){return 65535;}return 0;}','return f(1)>0;',1,b''),
        ('int f(unsigned x){if(x){return 65535;}return 0;}','return f(1)<0;',1,b''),
        ('int f(int x){if(x){return 8;}return 9;}','int a[2]={34,f(1)};return a[0]+a[1];',42,b''),
        ('int f(int x){if(x){return 1;}return 0;}','return (0&&f(1))+(1||f(0));',1,b''),
        ('int f(int x){atlasos_putc(48+x);if(x){return x;}return 2;}','return f(f(1)+f(2));',3,b'123'),
        ('int f(int x){if(x){return 4;}else{if(x==0){return 42;}else{return 7;}}}','return f(0);',42,b''),
    ]
    rng=random.Random(0x16c08)
    for _ in range(16):
        a,b=(rng.randrange(65536) for i in range(2));c=rng.randrange(2)
        rows.append(('int f(int a,int b,int c){if(c){return a-b;}else{return b-a;}}',
                     f'return 7+f({a},{b},{c});',(7+(a-b if c else b-a))&65535,b''))
    return [(source(h,b),v,o) for h,b,v,o in rows]+[
        ((ROOT/'Software/sdk/CRETURN.c').read_text(),42,b'Fruehe Rueckgabe: 42\n')]

def fault_cases():
    return [
        source('int f(int x){if(x){return 42;}return 7/0;}','atlasos_print_text("HIDDEN");return f(0);'),
        source('int f(int x){int a[2]={1,2};if(x){return a[4];}return 0;}','return 13+f(1);'),
        source('int f(int x){if(x){for(;;){}}return 42;}','atlasos_print_text("HIDDEN");return f(1);'),
        source('','atlasos_print_text("HIDDEN");if(1){return 7/0;}return 42;'),
    ]

def paired_cases():
    # Both versions implement exactly the same clamp function with output.
    # This is not a compiler-wide speedup claim: only two equivalent
    # source forms on the identical test-only RTL fixture.
    before='int clamp(int n){int r=n;if(n<0){r=0;}else{if(n>42){r=42;}}return r;}'
    after='int clamp(int n){if(n<0){return 0;}if(n>42){return 42;}return n;}'
    rows=[]
    for n,value in [(-7,0),(21,21),(73,42)]:
        body=f'return clamp({n});'
        for name,helper in [('result_local',before),('early_return',after)]:
            rows.append((name,n,source(helper,body,header=False),value,b''))
    return rows

class Returns(unittest.TestCase):
    def test_reference(self):
        for s,v,o in success_cases():
            with self.subTest(s=s):
                result=run(compile_source(s),api=True)
                self.assertEqual((result.value,result.output),(v,o))
    def test_paired_reference(self):
        for name,n,s,value,output in paired_cases():
            with self.subTest(form=name,n=n):
                r=run(compile_source(s),api=True)
                self.assertEqual((r.value,r.output),(value,output))
    def test_fault(self):
        for s,code in zip(fault_cases(),('ATX_STACK','ATX_STACK','ATX_BUDGET','ATX_STACK')):
            with self.subTest(s=s),self.assertRaises(ProgramError) as err:run(compile_source(s),api=True)
            self.assertEqual(err.exception.code,code)
    def test_invalid(self):
        rows=[
            ('','if(1){return 42;}'), ('','if(1){return 42;}else{}'),
            ('','if(1){return 42;}else{return 7;}return 9;'),
            ('','if(1){return 42;atlasos_putc(1);}return 9;'),
            ('','while(1){return 42;}'), ('','for(;;){return 42;}'),
            ('','if(1){return;}return 42;'), ('','if(1)return 42;return 0;'),
            ('','if(0){return unknown;}return 42;'),
            ('','if(0){return 42;unknown();}return 42;'),
            ('int f(int x){if(x){return 1;}}','return f(1);'),
            ('int f(int x){if(x){return 1;}else{x=2;}}','return f(1);'),
            ('int f(int x){if(x){return 1;}else{return 2;}x++;return x;}','return f(1);'),
            ('int f(int x){if(x){return;}return 42;}','return f(1);'),
            ('int f(int x){if(x){return f(0);}return 42;}','return f(0);'),
            ('int f(int x){if(x){return y;}return 42;}','int y=1;return f(1);'),
        ]
        for h,b in rows:
            with self.subTest(h=h,b=b),self.assertRaises(ValueError):compile_source(source(h,b))
    def test_legacy_bytes(self):
        from test_atlas_c_m11e import Functions
        Functions().test_legacy_bytes()
        raw=b''.join(compile_source(s) for s in [x[0] for x in old_success()]+old_fault())
        self.assertEqual(hashlib.sha256(raw).hexdigest(),LEGACY)
    def test_mutations(self):
        compiler=(ROOT/'Software/sdk/atlas_c.py').read_text()
        mutants={
            'missing_return_jump':('if depth:return_jumps.append(p.jump())','if depth:pass'),
            'wrong_nested_join':('for branch in return_jumps:p.patch(branch)\n        finally:',
                                 'for branch in return_jumps:p.patch(branch,0)\n        finally:'),
            'wrong_branch_path_merge':('ended=true_returns and ended','ended=true_returns or ended'),
            'wrong_branch_fallthrough':('done=None if true_returns else p.jump()','done=None'),
            'loop_does_not_restore_fallthrough':('ended=False # a loop may not execute, or may break',
                                                   'pass # incorrect loop analysis'),
        }
        for name,(old,new) in mutants.items():
            with self.subTest(mutation=name):
                self.assertIn(old,compiler)
                ns={'__name__':'atlas_c_mutant'}
                exec(compile(compiler.replace(old,new,1),'<test mutation>','exec'),ns)
                caught=False
                for src,val,out in success_cases():
                    try:
                        result=run(ns['compile_source'](src),api=True)
                        if (result.value,result.output)!=(val,out):caught=True;break
                    except ValueError:caught=True;break
                self.assertTrue(caught,'incorrect implementation survived')
    def test_actual_guest(self):
        with tempfile.TemporaryDirectory() as d:
            build_boot(d,program=True,api=True)
            base=Path(d);words=[int(line,16) for line in (base/'atlas_boot.hex').read_text().splitlines()]
            labels=first_pass((base/'atlas_boot.asm').read_text().splitlines());m=Guarded()
            for s in [x[0] for x in success_cases()]+fault_cases()+[cw('return 42;')]:
                check(m,words,labels,compile_source(s),api=True)
LEGACY="ad3478983cb02ab098237d9ba50a5f0d7eb566546cb61fe2a05c446a424a7317"
if __name__=='__main__':unittest.main()

"""M11e: typed, bounded nonrecursive local functions and inline ABI."""
import hashlib,random,tempfile,unittest
from pathlib import Path
from test_atlas_c_m11 import cw
from test_atlas_c_m11d import success_cases as old_success,fault_cases as old_fault
from atlas_c import compile_source
from atlas_program import run,ProgramError
from test_atlas_program_guest import Guarded,check
from build_atlas_os_boot import build_boot
from hackasm import first_pass
ROOT=Path(__file__).resolve().parents[1]

def source(helpers,body,*,header=True,forward=False):
    main='int main(void){'+body+'}'
    return ('#include "atlasos.h"\n' if header else '')+(main+'\n'+helpers if forward else helpers+'\n'+main)

def success_cases():
    rows=[
        ('int f(int x){return x+1;}','return f(41);',42,b''),
        ('int f(void){return 42;}','return f();',42,b''),
        ('int f(int a,int b){return a-b;}','return f(47,5);',42,b''),
        ('int f(int a,int b,int c,int d){return a-b+c-d;}','return f(44,2,3,3);',42,b''),
        ('int f(int x){return x+1;}','return f(f(40));',42,b''),
        ('int f(int a,int b){return a-b;} int g(int x){return x+1;}','return f(g(42),g(0));',42,b''),
        ('int f(int x){int a=x+1; x+=10; return a;}','int x=41; return f(x)+(x-41);',42,b''),
        ('int f(int x){int a[2]={x,x+1}; return a[1];}','int a[2]={41,f(41)}; return a[1];',42,b''),
        ('int f(int x){int a=x; a++; return a;}','int x=0; int s=0; for(x=0;x<3;x++){s+=f(x);} return s;',6,b''),
        ('int f(int x){int i=0; int s=0; for(i=0;i<x;i++){if(i==1){continue;}s+=i;} return s;}','return f(5);',9,b''),
        ('int f(int x){int v=0; if(x){v=42;}else{v=7;}return v;}','return f(1);',42,b''),
        ('unsigned f(unsigned x){return x;}','return f(65535)>0;',1,b''),
        ('int f(unsigned x){return x;}','return f(65535)<0;',1,b''),
        ('unsigned f(int x){return x;}','return f(-1)/2;',32767,b''),
        ('int f(int x){return x;}','return f(-7)/3;',65534,b''),
        ('unsigned f(unsigned x){return x/2;}','return f(65535);',32767,b''),
        ('int f(int x){return x*2;}','return f(21);',42,b''),
        ('int f(int x){atlasos_putc(48+x);return x;}','return f(f(1)+f(2));',3,b'123'),
        ('int f(int x){atlasos_putc(48+x);return x;} int g(int a,int b){return a-b;}','return g(f(3),f(1));',2,b'31'),
        ('int f(void){atlasos_putc(88);return 1;}','return (0&&f())+(1||f());',1,b''),
        ('int f(void){atlasos_putc(65);return 9;}','f();return 42;',42,b'A'),
        ('int f(int x){return x+1;}','int a[2]={f(1),f(2)}; a[f(0)]+=39; return a[1];',42,b''),
        ('int f(int x){int i=0;while(i<x){i++;if(i==3){break;}}return i;}','int i=0;int s=0;for(i=0;i<4;i++){s+=f(i);}return s;',6,b''),
    ]
    rng=random.Random(0x16c07)
    for _ in range(12):
        a,b=(rng.randrange(65536) for i in range(2))
        rows.append(('int f(int a,int b){return a-b;} int g(int a){return a+2;}',
                     f'return g(f({a},{b}));',(a-b+2)&65535,b''))
    return [(source(h,b),v,o) for h,b,v,o in rows]+[
        (source('int f(int x){return x+1;}','return f(41);',header=False,forward=True),42,b''),
        (source('int f(int x){return g(x);} int g(int x){return x+1;}','return f(41);'),42,b''),
        ((ROOT/'Software/sdk/CFUNC.c').read_text(),42,b'Funktion: 42\n')]

def fault_cases():
    return [
        source('int f(int x){return 7/x;}','atlasos_print_text("HIDDEN");return f(0);'),
        source('int f(int x){int a[2]={1,2};return a[x];}','return 42+f(2);'),
        source('int f(void){for(;;){}return 0;}','atlasos_print_text("HIDDEN");return f();'),
    ]

class Functions(unittest.TestCase):
    def test_reference(self):
        for s,v,o in success_cases():
            with self.subTest(s=s):
                r=run(compile_source(s),api=True)
                self.assertEqual((r.value,r.output),(v,o))
    def test_fault(self):
        for s,code in zip(fault_cases(),('ATX_STACK','ATX_STACK','ATX_BUDGET')):
            with self.subTest(s=s),self.assertRaises(ProgramError) as err:run(compile_source(s),api=True)
            self.assertEqual(err.exception.code,code)
    def test_invalid(self):
        rows=[
            ('int f(int x){return f(x);}','return f(1);'),
            ('int f(int x){return g(x);} int g(int x){return f(x);}','return f(1);'),
            ('int f(int x){return x;}','return f();'),
            ('int f(int x){return x;}','return f(1,2);'),
            ('int f(int x){return x;}','return 0;'), # unused definitions unsupported
            ('int f(int x){return y;}','int y=42;return f(y);'),
            ('int f(int x){int x=42;return x;}','return f(1);'),
            ('int f(int x){return x;}','int f=1;return f;'),
            ('int f(int f){return f;}','return f(1);'),
            ('int f(int x){if(x){return 1;}return 0;}','return f(1);'),
            ('int f(int x){x++;}','return f(1);'),
            ('int f(int x){return x;x++;}','return f(1);'),
            ('int f(int x){break;return x;}','int i=0;while(i<1){i=f(1);}return i;'),
            ('int f(int *x){return 1;}','return f(1);'),
            ('int f(int x[2]){return 1;}','return f(1);'),
            ('int f(int x,int x){return x;}','return f(1,2);'),
            ('int f(int a,int b,int c,int d,int e){return a;}','return f(1,2,3,4,5);'),
            ('void f(void){return;}','f();return 0;'),
            ('int f(){return 1;}','return f();'),
            ('static int f(void){return 1;}','return f();'),
            ('int f(void);','return f();'),
            ('int g=42; int f(void){return g;}','return f();'),
            ('int atlasos_version(void){return 0;}','return atlasos_version();'),
            ('int f(void){return main();}','return f();'),
            ('int f(void){int a[16]={1};int b[16]={2};int c[16]={3};int d[16]={4};return a[0];}','int x=f();return x;'),
            ('int f(int x){return x;}','int a[16]={1};int b[16]={1};int c[16]={1};int d[16]={f(1)};return 0;'),
        ]
        for h,b in rows:
            with self.subTest(h=h,b=b),self.assertRaises(ValueError):compile_source(source(h,b))
    def test_legacy_bytes(self):
        from test_atlas_c_m11d import AtlasCM11d
        AtlasCM11d().test_legacy_bytes()
        raw=b''.join(compile_source(s) for s in [x[0] for x in old_success()]+old_fault())
        self.assertEqual(hashlib.sha256(raw).hexdigest(),LEGACY)
    def test_actual_guest(self):
        with tempfile.TemporaryDirectory() as d:
            build_boot(d,program=True,api=True)
            base=Path(d);words=[int(line,16) for line in (base/'atlas_boot.hex').read_text().splitlines()]
            labels=first_pass((base/'atlas_boot.asm').read_text().splitlines());m=Guarded()
            for s in [x[0] for x in success_cases()]+fault_cases()+[cw('return 42;')]:
                check(m,words,labels,compile_source(s),api=True)
LEGACY="2230b4fa789e570d9cccf132bfff019125da05d8fd91ebca3ed7ce2037b7594f"
if __name__=='__main__':unittest.main()

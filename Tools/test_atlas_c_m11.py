"""M11 increment: C89-style scalar control and exact C truth values on ATX2."""
import random,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_c import compile_source
from atlas_program import run,ProgramError
from test_atlas_program_guest import Guarded,check
from build_atlas_os_boot import build_boot
from hackasm import first_pass

def cw(body):
    return '#include "atlasos.h"\nint main(void) {\n'+body+'\n}\n'

def success_cases():
    cases=[
        ('int i=0; int sum=0; for(i=1;i<=5;i++){sum+=i;} return sum;',15,b''),
        ('int i=0; int j=0; int sum=0; for(i=0;i<6;++i){if(i==2){continue;} if(i==5){break;} for(j=0;j<3;j++){if(j==1){continue;} sum+=i;} } return sum;',16,b''),
        ('int i=5; int x=0; while(i){i--; if(i==2){continue;} if(i==1){break;} ++x;} return x;',2,b''),
        ('int i=0; for(;;){i++; if(i==3){break;}} return i;',3,b''),
        ('int i=65535; i+=2; i-=3; --i; return i;',65533,b''),
        ('int x=0; for(;0;x++){x=42;} return x;',0,b''),
        ('int i=0; for(;i<3;){++i;} return i;',3,b''),
        ('int a=32768; unsigned int b=32768U; int r=(a<0)+(b>0)+(a==b)+(a>b); return r;',3,b''),
        ('int x=0; int y=2; int z=5; return (x||y)+(y&&z)+(!x)+(!z);',3,b''),
        ('return (0 || 2) + ((4 && 0) | 4) + (!0);',6,b''),
        ('return (32768U > 0) < -1;',0,b''),
        ('unsigned int x=0xff00U; x|=0xa5; x&=0x0fff; x^=0x55; return ~x;',0xf00f,b''),
        ('atlasos_print_text("Hallo Atlas16!\\n"); return atlasos_version()+41;',42,b'Hallo Atlas16!\n'),
        ('int i=0; for(i=0;i<3;i++){atlasos_print_text("Hi!\\n");} return i;',3,b'Hi!\nHi!\nHi!\n'),
        ('int i=0; for(i=0;i<3;i++){if(i==1){continue;} atlasos_putc(48+i);} atlasos_putc(10); return 42;',42,b'02\n'),
        ('return (0 && atlasos_version()) || (1 || atlasos_version());',1,b''),
    ]
    rng=random.Random(0x16c)
    def signed(a):return a if a<32768 else a-65536
    for a,b in [(0,0),(0,65535),(32768,32767),(65535,32768)]+[(rng.randrange(65536),rng.randrange(65536)) for _ in range(16)]:
        cases.extend([
          (f'return ({a}<{b})+({a}U>{b})+({a}=={b});',int(signed(a)<signed(b))+int(a>b)+int(a==b),b''),
          (f'return (({a} & {b}) | (~{a} ^ {b}));',((a&b)|((~a)^b))&65535,b''),
          (f'return ({a} && {b}) + ({a} || {b}) + !{a};',int(bool(a and b))+int(bool(a or b))+int(not a),b''),
        ])
    examples=[('CHELLO',0,b'Hello Atlas16!\n'),('CSUM',42,b'Summe ohne 3:\n12\n'),
              ('CBITS',1,b'Bit 2 gesetzt, Bit 1 frei.\n1\n')]
    for name,val,out in examples:
        f=ROOT/'Software/sdk'/(name+'.c')
        source=f.read_text()
        assert source.strip() in (ROOT/'Doc/AtlasC-Handbuch.md').read_text(),name
    return [(cw(b),v,o) for b,v,o in cases]+[((ROOT/'Software/sdk'/(name+'.c')).read_text(),v,o)
            for name,v,o in examples]+[(cw('int a=12; int b=30; int result=0; result=a+b; atlasos_print_int(result); return result;'),42,b'42\n')]

class AtlasCM11(unittest.TestCase):
    def test_reference(self):
        for source,val,out in success_cases():
            with self.subTest(source=source):
                raw=compile_source(source);r=run(raw,api=True)
                self.assertEqual((r.value,r.output),(val,out))
    def test_short_circuit_skips_right_operand(self):
        for lhs,op,expected in [(0,'&&',0),(1,'||',1)]:
            a=run(compile_source(cw(f'return {lhs} {op} atlasos_version();')),api=True)
            b=run(compile_source(cw(f'return {lhs} {op} (atlasos_version()+16384);')),api=True)
            self.assertEqual((a.value,a.steps),(expected,b.steps))
        self.assertGreater(run(compile_source(cw('return 1 && (atlasos_version()+1);')),api=True).steps,
                           run(compile_source(cw('return 0 && (atlasos_version()+1);')),api=True).steps)
    def test_bounds_reject(self):
        bodies=['break; return 0;','continue; return 0;','for(int i=0;i<1;i++){} return 0;',
                'int i=0; for(i=0;i<2;i++) i++; return i;',
                'int i=0; for(i=0;i<2;atlasos_putc(65)){} return i;',
                'int i=0; return i++;','int i=0; return 1+(i=2);',
                'int i=0; for(i=0;i<2;i++,i++){} return 0;',
                'return 0 && unknown();','return 1 || unknown;',
                'atlasos_print_text("bad\\t"); return 0;','atlasos_print_text(65); return 0;',
                'atlasos_print_text("Ä"); return 0;','atlasos_print_text("A"*2); return 0;',
                'atlasos_print_text("'+'a'*257+'"); return 0;']
        for b in bodies:
            with self.subTest(body=b),self.assertRaises(ValueError):compile_source(cw(b))
        with self.assertRaises(ProgramError) as e:run(compile_source(cw('atlasos_print_text("x"); for(;;){} return 0;')),api=True)
        self.assertEqual(e.exception.code,'ATX_BUDGET')
    def test_actual_guest(self):
        with tempfile.TemporaryDirectory() as d:
            build_boot(d,program=True,api=True)
            base=Path(d);words=[int(line,16) for line in (base/'atlas_boot.hex').read_text().splitlines()]
            labels=first_pass((base/'atlas_boot.asm').read_text().splitlines());m=Guarded()
            for source,val,out in success_cases():
                raw=compile_source(source);check(m,words,labels,raw,api=True)
            check(m,words,labels,compile_source(cw('atlasos_print_text("x"); for(;;){} return 0;')),api=True)
if __name__=='__main__':unittest.main()

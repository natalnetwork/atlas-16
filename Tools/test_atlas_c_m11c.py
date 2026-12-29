"""M11c: independently specified 16-bit division/remainder and real guest."""
import hashlib,random,tempfile,unittest
from pathlib import Path
from test_atlas_c_m11 import cw,success_cases as m11a
from test_atlas_c_m11b import signed,success_cases as m11b
from atlas_c import compile_source
from atlas_program import run,ProgramError
from test_atlas_program_guest import Guarded,check
from build_atlas_os_boot import build_boot
from hackasm import first_pass

def quotient_remainder(a,b,unsigned):
    if not unsigned:a,b=signed(a),signed(b)
    q=abs(a)//abs(b)
    if (a<0)!=(b<0):q=-q
    return q&65535,(a-q*b)&65535

def success_cases():
    cases=[
        ('return 100/7;',14,b''),
        ('return -100%7;',65534,b''),
        ('return 100%-7;',2,b''),
        ('return -100/-7;',14,b''),
        ('return 32768/-1;',32768,b''),
        ('return 32768%-1;',0,b''),
        ('return -7/3U;',21843,b''),
        ('return -7%3U;',0,b''),
        ('return 7/-3;',65534,b''),
        ('int a=-7; a/=3U; return a;',21843,b''),
        ('int a=-7; a%=3U; return a;',0,b''),
        ('unsigned int a=65535U; a/=-2; return a;',1,b''),
        ('int a=-100; a/=7; a%=3; return a;',65534,b''),
        ('return (100/5)/(20/4)+(7%3);',5,b''),
        ('return 2+200/25*3%7;',5,b''),
        ('return ((3*14)/(1<<2))+(25%(12>>1));',11,b''),
        ('return (0 && (1/0))+(1 || (1%0));',1,b''),
        ('return (32768U/2)<0;',0,b''),
        ('return (32768/2)<0;',1,b''),
        ('return (0 && (8/0));',0,b''),
        ('return 1 || (8%0);',1,b''),
        ('int a=100; atlasos_print_int(a/-7); return a%7;',2,b'-14\n'),
        ('int a=100; int i=0; for(i=0;i<3;i++){a/=2;} return a;',12,b''),
    ]
    edges=[0,1,2,3,7,32767,32768,32769,65534,65535]
    pairs=[(a,b) for a,b in zip(edges, reversed(edges)) if b]
    pairs += [(a,b) for a in (0,1,32768,65535) for b in (1,32768,32769,65535)]
    rng=random.Random(0x16c05)
    pairs += [(rng.randrange(65536),rng.randrange(1,65536)) for _ in range(24)]
    for i,(a,b) in enumerate(pairs):
        for unsigned in (False,True):
            q,r=quotient_remainder(a,b,unsigned)
            su='U' if unsigned and i%2==0 else ''
            tu='U' if unsigned and i%2==1 else ''
            cases.extend([(f'return {a}{su}/{b}{tu};',q,b''),(f'return {a}{su}%{b}{tu};',r,b'')])
    decl=' '.join(f'int v{i}={i};' for i in range(55))
    cases.append((decl+' v54/=3; atlasos_print_int(v54); return v54;',18,b'18\n'))
    demo=(Path(__file__).resolve().parents[1]/"Software/sdk/CDIV.c").read_text()
    return [(cw(src),v,o) for src,v,o in cases]+[(demo,2,b"Gruppen: 14\nRest: 2\n")]

def fault_cases():
    return [cw(x) for x in ('return 1/0;','return 65535U%0;',
        'int x=1; int z=0; x/=z; return x;',
        'int x=1; int z=0; x%=z; return x;',
        'atlasos_print_text("hidden"); return 3/(2-2);',
        'return 1+(2+(3+(4/0)));','return 1 && (7/0);',
        'return 0 || (7%0);')]

class AtlasCM11c(unittest.TestCase):
    def test_reference(self):
        for source,value,output in success_cases():
            with self.subTest(source=source):
                result=run(compile_source(source),api=True)
                self.assertEqual((result.value,result.output),(value,output))
                self.assertLessEqual(result.steps,4096)
    def test_faults(self):
        for source in fault_cases():
            with self.subTest(source=source),self.assertRaises(ProgramError) as err:
                run(compile_source(source),api=True)
            self.assertEqual(err.exception.code,'ATX_STACK')
    def test_slots(self):
        decl=' '.join(f'int v{i}={i};' for i in range(56))
        with self.assertRaisesRegex(ValueError,'division reserves slots'):
            compile_source(cw(decl+' return 1 || (v55/2);'))
        self.assertEqual(run(compile_source(cw(decl+' return v55*2;')),api=True).value,110)
    def test_legacy_bytes(self):
        raw=b''.join(compile_source(s) for s,_,_ in m11a()+m11b())
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         '9ac1b59caae463244555d72b80cb4ded0e378ffeb2d00e9f9f6a26f21e792e2c')
    def test_actual_guest(self):
        with tempfile.TemporaryDirectory() as d:
            build_boot(d,program=True,api=True)
            base=Path(d);words=[int(line,16) for line in (base/'atlas_boot.hex').read_text().splitlines()]
            labels=first_pass((base/'atlas_boot.asm').read_text().splitlines());m=Guarded()
            for source in [s for s,_,_ in success_cases()]+fault_cases()+[cw('return 42;')]:
                check(m,words,labels,compile_source(source),api=True)
if __name__=='__main__':unittest.main()

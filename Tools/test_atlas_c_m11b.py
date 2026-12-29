"""M11b: bounded modular multiply and 16-bit shifts on the unchanged ATX2."""
import random,sys,tempfile,unittest
from pathlib import Path
from test_atlas_c_m11 import cw
from test_atlas_program_guest import Guarded,check
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from atlas_c import compile_source
from atlas_program import run

def signed(x):return x if x<32768 else x-65536
def success_cases():
    cases=[
        ('int a=7; int b=9; return a*b;',63,b''),
        ('return (2*3)*(4*5)+6*7;',162,b''),
        ('int a=3; int b=5; a*=b*2; return a;',30,b''),
        ('int x=3; x<<=4; x>>=2; return x;',12,b''),
        ('int a=1; int b=0; for(b=0;b<4;b++){a*=3;} return a;',81,b''),
        ('return ((1 << 15U) >> 15)==65535;',1,b''),
        ('return ((1U << 15) >> 15)==1;',1,b''),
        ('return (1<<15U)<0;',1,b''),
        ('return ((32768>>1U)<0);',1,b''),
        ('return ((1<<3)*(0x8001U>>15))+(2*2);',12,b''),
        ('int a=4096; atlasos_print_int(a*9); atlasos_print_word(a*9); return a*9;',36864,b'-28672\n36864\n'),
        ('return 0 && (65535*65535);',0,b''),
    ]
    rng=random.Random(0x16b)
    vals=[0,1,2,32767,32768,32769,65534,65535]+[rng.randrange(65536) for _ in range(10)]
    for a,b in zip(vals,reversed(vals)):
        cases.append((f'int a={a}; unsigned int b={b}U; return a*b;',a*b&65535,b''))
    for i,n in enumerate([0,1,2,7,8,14,15,16,17,32768,65535]):
        a=vals[i]
        for op,expr,expected in [
            ('<<',f'{a}<<{n}',(a<<n)&65535 if n<16 else 0),
            ('>>',f'{a}>>{n}U',(signed(a)>>min(n,16))&65535),
            ('u>>',f'{a}U>>{n}',a>>min(n,16))]:
            cases.append((f'return {expr};',expected,b''))
    # All sign-bit boundaries, including negative shift count (represented as a word).
    for n in (0,1,15,16,65535):
        cases.extend([(f'return 32768>>{n};',(signed(32768)>>min(n,16))&65535,b''),
                      (f'return 65535U>>{n};',65535>>min(n,16),b'')])
    cases.append(('return 1 << -1;',0,b''))
    cases.append(('return 32768 >> -1;',65535,b''))
    # 57 ordinary locals plus four arithmetic and three numerical-print slots.
    decl=' '.join(f'int v{i}={i};' for i in range(57))
    cases.append((decl+' v56*=2; atlasos_print_int(v56); return v56;',112,b'112\n'))
    source=(Path(__file__).resolve().parents[1]/'Software/sdk/CMATH.c').read_text()
    return [(cw(src),v,o) for src,v,o in cases]+[(source,165,b'Offset: 165\nMaske: 128\nSigned: -2048\n')]

class AtlasCM11b(unittest.TestCase):
    def test_reference(self):
        for source,value,output in success_cases():
            with self.subTest(source=source):
                result=run(compile_source(source),api=True)
                self.assertEqual((result.value,result.output),(value,output))
                self.assertLessEqual(result.steps,4096)
    def test_arithmetic_does_not_alias_locals(self):
        decl=' '.join(f'int v{i}={i};' for i in range(58))
        with self.assertRaisesRegex(ValueError,"arithmetic reserves slots"):compile_source(cw(decl+' return v57*2;'))
        self.assertEqual(run(compile_source(cw(decl+' return v57+2;')),api=True).value,59)
    def test_actual_guest(self):
        with tempfile.TemporaryDirectory() as d:
            build_boot(d,program=True,api=True)
            base=Path(d);words=[int(line,16) for line in (base/'atlas_boot.hex').read_text().splitlines()]
            labels=first_pass((base/'atlas_boot.asm').read_text().splitlines());m=Guarded()
            for source,_,_ in success_cases():
                check(m,words,labels,compile_source(source),api=True)
if __name__=='__main__':unittest.main()

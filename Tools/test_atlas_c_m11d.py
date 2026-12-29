"""M11d bounded local arrays: native behavior, fault isolation, legacy bytes."""
import hashlib,random,tempfile,unittest
from pathlib import Path
from test_atlas_c_m11 import cw,success_cases as m11a
from test_atlas_c_m11b import success_cases as m11b
from test_atlas_c_m11c import success_cases as m11c,fault_cases as old_faults
from atlas_c import compile_source
from atlas_program import run,ProgramError
from test_atlas_program_guest import Guarded,check
from build_atlas_os_boot import build_boot
from hackasm import first_pass

def success_cases():
    cases=[
        ('int a[3]={1,2,3}; return a[1];',2,b''),
        ('int a[4]={9}; return a[3];',0,b''),
        ('int a[2]={1,2}; int b=a[1]; return b;',2,b''),
        ('int a=3; int b[3]={a, a+1}; int c=8; return b[1]+c;',12,b''),
        ('int a[3]={1,0,2}; int b[2]={9,7}; return a[a[b[1]-7]];',0,b''),
        ('int a[4]={2,4,6,8}; int i=2; a[i]=a[i-1]+5; return a[2];',9,b''),
        ('int a[2]={2,7}; int i=1; a[i]+=a[0]; a[0]--; ++a[i]; return a[0]+a[1];',11,b''),
        ('int a[2]={3,4}; int i=1; a[i]*=a[0]; a[i]>>=1; return a[i];',6,b''),
        ('int a[2]={3,32}; int i=1; a[i]/=a[0]; a[i]%=4; return a[i];',2,b''),
        ('int a[2]={0,32768}; unsigned int b[1]={32768U}; return (a[1]<0)+(b[0]>0);',2,b''),
        ('unsigned int a[1]={65535U}; a[0]/=2; return a[0];',32767,b''),
        ('int a[1]={-7}; a[0]/=3U; return a[0];',21843,b''),
        ('int a[2]={3,4}; return (0 && a[-1])+(1 || a[65535U]);',1,b''),
        ('int a[16]={0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}; int i=15; return a[i];',15,b''),
        ('int a[2]={1,2}; int i=0; for(a[i]=3;i<1;a[i]++){i++;} return a[0]+a[1];',6,b''),
        ('int a[2]={0,1}; int b[2]={4,7}; a[a[1]]=b[a[0]]; return a[1];',4,b''),
    ]
    for op,expected in [('-=',6),('&=',8),('|=',11),('^=',3),('<<=',36)]:
        cases.append((f'int a[1]={{9}}; a[0]{op}'+('2' if op=='<<=' else '3' if op in ('-=','|=') else '8' if op=='&=' else '10')+'; return a[0];',expected,b''))
    rng=random.Random(0x16c06)
    for n in [1,2,3,4,7,8,16]:
        vals=[rng.randrange(65536) for _ in range(n)]
        for i in range(n):
            cases.append((f'int a[{n}]={{{",".join(map(str,vals))}}}; int i={i}; return a[i];',vals[i],b''))
    cases.append(('int a[16]={1}; int b[16]={2}; int c[16]={3}; int d[16]={4}; return d[0]+a[0];',5,b''))
    demo=(Path(__file__).resolve().parents[1]/'Software/sdk/CARRAY.c').read_text()
    return [(cw(s),v,o) for s,v,o in cases]+[(demo,42,b'Summe: 42\n')]

def fault_cases():
    return [cw(s) for s in (
        'int a[2]={1,2}; return a[-1];',
        'int a[2]={1,2}; return a[2];',
        'int a[2]={1,2}; return a[65535U];',
        'int a[2]={1,2}; int i=2; a[i]=7; return a[0];',
        'int a[2]={1,2}; int i=-1; a[i]+=7; return a[0];',
        'int a[2]={1,2}; a[2]++; return a[0];',
        'int a[2]={1,2}; atlasos_print_text("HIDDEN"); return 42+a[3];',
        'int a[2]={1,2}; int b[1]={2}; return a[b[0]];',
        'int a[2]={1,2}; return 1 && a[2];',
        'int a[2]={1,2}; int i=1; a[i]/=0; return a[0];')]

class AtlasCM11d(unittest.TestCase):
    def test_reference(self):
        for src,val,out in success_cases():
            with self.subTest(src=src):
                r=run(compile_source(src),api=True)
                self.assertEqual((r.value,r.output),(val,out))
    def test_faults(self):
        for src in fault_cases():
            with self.subTest(src=src),self.assertRaises(ProgramError) as err:
                run(compile_source(src),api=True)
            self.assertEqual(err.exception.code,'ATX_STACK')
    def test_invalid(self):
        for src in ('int a[2]; return 0;', 'int a[0]={1}; return 0;',
                    'int a[17]={1}; return 0;', 'int a[]={1}; return 0;',
                    'int i=2; int a[i]={1}; return 0;', 'int a[2][2]={{1},{2}}; return 0;',
                    'int a[1]={1,2}; return 0;', 'int a[2]=1; return 0;',
                    'int a[2]={[1]=1}; return 0;', 'int a[2]={1,2}; return a;',
                    'int a[2]={1,2}; a=1; return 0;', 'int a=1; return a[0];',
                    'int a[2]={1,2}; return a[0][0];', 'int a[2]={1,2}; return a[0]++;',
                    'int a[2]={1,2}; int a=1; return 0;', 'int a[2]={a[0],2}; return 0;',
                    'int a[2]={1,2}; int *p=a; return 0;',
                    'int a[16]={1}; int b[16]={1}; int c[16]={1}; int d[16]={1}; int e=1; return 0;',
                    'int a[16]={1}; int b[16]={1}; int c[16]={1}; int d[8]={1}; return a[0]/2;',
                    'int a[16]={1}; int b[16]={1}; int c[16]={1}; int d[10]={1}; return a[0]*2;',
                    'int a[16]={1}; int b[16]={1}; int c[16]={1}; int d[16]={1}; atlasos_print_int(a[0]);return 0;'):
            with self.subTest(src=src),self.assertRaises(ValueError):compile_source(cw(src))
    def test_legacy_bytes(self):
        raw=b''.join(compile_source(src) for src in [x[0] for x in m11a()+m11b()+m11c()]+old_faults())
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'81fc8dcdeae797419e9728f799cd4bd29da5243bd3bee3edc63c12e364eb487d')
    def test_actual_guest(self):
        with tempfile.TemporaryDirectory() as d:
            build_boot(d,program=True,api=True)
            base=Path(d);words=[int(line,16) for line in (base/'atlas_boot.hex').read_text().splitlines()]
            labels=first_pass((base/'atlas_boot.asm').read_text().splitlines());m=Guarded()
            for source in [s for s,_,_ in success_cases()]+fault_cases()+[cw('return 42;')]:
                check(m,words,labels,compile_source(source),api=True)
if __name__=='__main__':unittest.main()

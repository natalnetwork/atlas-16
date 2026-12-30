"""M11h direct checked return dispatch, preserving C09 and inline bytes."""
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from atlas_c import compile_source
from atlas_program import run, ProgramError
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atlas_c_m11g import (
    Shared, cw, source, success_cases as old_success,
    fault_cases as old_faults, paired_cases as old_pairs,
)
from test_atlas_program_guest import Guarded, check

FORMS=('inline','shared','fast-shared')
EXPECTED_FAULTS=('ATX_STACK','ATX_STACK','ATX_BUDGET','ATX_STACK','ATX_STACK','ATX_OUTPUT')
PREVIOUS_SHARED_SHA='45a870ffb41afd2efa1b1c4cec58a3fa45c6760bb8391f45eb0976e7f21a5b26'

def build(src,form='fast-shared'):
    if form=='inline':return compile_source(src)
    if form=='shared':return compile_source(src,shared_calls=True)
    if form=='fast-shared':return compile_source(src,fast_shared_calls=True)
    raise ValueError(form)

def success_cases():
    # Visit every late continuation, including multiple callers, and preserve
    # a nonempty operand stack beneath the result.
    helper='int f(int x){return x+1;}'
    return old_success()+[
        (source(helper,'return '+'+'.join('f(%d)'%i for i in range(12))+';',header=False),78,b''),
        (source(helper,'int i=0;int t=0;while(i<12){t=t+f(i);i++;}return t;'),
         78,b''),
        (source('int f(int x){return x;} int g(int x){return f(x)+f(2);}',
                'return 10+f(g(20))+g(8);'),42,b''),
        (source('unsigned int f(unsigned int x){return x;}',
                'return f(0xffffu)+f(32768u);'),32767,b''),
        ((Path(__file__).resolve().parents[1]/'Software/sdk/CFAST.c').read_text(),
         42,b'Direkte Rueckkehr: 42\n'),
    ]

def fault_cases():
    return old_faults()

def pairs():
    # Re-run the exact C09 paired cases plus repeated hot last continuation.
    result=[(f'c09-{n}',s,v,o) for n,s,v,o in old_pairs()]
    h='int f(int x){return x+1;}'
    result.extend([
      ('single',source(h,'return 41+f(0);',header=False),42,b''),
      ('twelve-sites',source(h,'return '+'+'.join('f(%d)'%i for i in range(12))+';',header=False),78,b''),
      ('hot-last',source(h,'int i=0;int n=f(0)+f(1)+f(2);while(i<12){n=n+f(i);i++;}return n;',header=False),84,b''),
    ])
    return result

def corruptions():
    """Every valid static caller token is edited separately to an invalid ID."""
    s=source('int f(int x){return x;}','atlasos_print_text("HIDDEN");return f(10)+f(11)+f(21);')
    raw=build(s)
    ops=list(struct.iter_unpack('<HH',raw[16:]))
    hits=[(i,ops[i][1]) for i in range(len(ops)-2)
          if ops[i][0]==1 and ops[i][1] in (1,2,3) and ops[i+1][0]==16 and ops[i+2][0]==13]
    assert [t for _,t in hits]==[1,2,3], hits
    for i,token in hits:
        for bad in (0,4,0x7fff,0x8000,0xffff):
            edit=bytearray(raw)
            struct.pack_into('<H',edit,16+4*i+2,bad)
            yield token,bad,bytes(edit)

class FastShared(unittest.TestCase):
    def test_native_semantics_and_static_size(self):
        for s,v,o in success_cases():
            with self.subTest(s=s):
                result=run(build(s),api=True)
                self.assertEqual((result.value,result.output),(v,o))
        for label,s,v,o in pairs():
            with self.subTest(label=label):
                old=build(s,'shared');new=build(s)
                a=run(old,api=True);b=run(new,api=True)
                self.assertEqual((a.value,a.output,b.value,b.output),(v,o,v,o))
                self.assertLess(len(new),len(old))
                self.assertLess(b.steps,a.steps)
                # Exactly one removed static instruction per existing
                # LOAD PUSH EQ JZ JMP dispatch sequence; no other change.
                ops=list(struct.iter_unpack('<HH',old[16:]))
                count=sum([op for op,_ in ops[i:i+5]]==[15,1,11,14,13] for i in range(len(ops)-4))
                self.assertEqual(len(old)-len(new),4*count)
    def test_legacy_bytes(self):
        previous=[s for s,_,_ in old_success()]+old_faults()+[s for _,s,_,_ in old_pairs()]
        self.assertEqual(hashlib.sha256(b''.join(build(s,'shared') for s in previous)).hexdigest(),PREVIOUS_SHARED_SHA)
        Shared().test_legacy()
        for s in (cw('return 42;'),cw('int n=3;return n+39;')):
            self.assertEqual(build(s),build(s,'inline'))
        # Reject non-boolean selectors instead of silently enabling mode.
        with self.assertRaises(ValueError):compile_source(cw('return 42;'),fast_shared_calls=1)
    def test_invalid_token_and_faults(self):
        for raw,code in [(build(s),c) for s,c in zip(fault_cases(),EXPECTED_FAULTS)]+[(r,'ATX_STACK') for _,_,r in corruptions()]:
            with self.assertRaises(ProgramError) as err:run(raw,api=True)
            self.assertEqual(err.exception.code,code)
    def test_cli_profiles(self):
        compiler=Path(__file__).resolve().parents[1]/'Software/sdk/atlas_c.py'
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'input.c';src.write_text(pairs()[0][1])
            for form,opt in (('inline',[]),('shared',['--shared-calls']),('fast-shared',['--fast-shared-calls'])):
                out=Path(d)/(form+'.ATX')
                cmd=[sys.executable,str(compiler),str(src),str(out),*opt]
                self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
                self.assertEqual(out.read_bytes(),build(src.read_text(),form))
                self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
                self.assertEqual(out.read_bytes(),build(src.read_text(),form))
            out=Path(d)/'conflicting.ATX'
            cmd=[sys.executable,str(compiler),str(src),str(out),'--shared-calls','--fast-shared-calls']
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertFalse(out.exists())
    def test_checked_return_mutants(self):
        compiler=(Path(__file__).resolve().parents[1]/'Software/sdk/atlas_c.py').read_text()
        mutants=(
           ("p.load(frame['ret']);p.push(site);p.sub()", "p.load(frame['ret']);p.push(site);p.bit_and()"),
           ("p.load(frame['ret']);p.push(site);p.sub()", "p.load(frame['ret']);p.push(1);p.sub()"),
           ("p.jump_if_zero(continuation)", "p.jump_if_zero(0)"),
           ("p.load(frame['ret']);p.push(site);p.sub()", "p.push(site);p.push(site);p.sub()"),
        )
        for old,new in mutants:
            with self.subTest(mutant=new):
                self.assertEqual(compiler.count(old),1)
                ns={'__name__':'atlas_c_mutant'}
                exec(compile(compiler.replace(old,new,1),'<fast return mutant>','exec'),ns)
                caught=False
                for _,src,v,o in pairs():
                    try:
                        result=run(ns['compile_source'](src,fast_shared_calls=True),api=True)
                        if (result.value,result.output)!=(v,o):caught=True;break
                    except ProgramError:caught=True;break
                self.assertTrue(caught)
    def test_source_rejections(self):
        for h,b in (
            ('int f(int x){return f(x);}','return f(1);'),
            ('int f(int x){if(0){return f(x);}return x;}','return f(42);'),
            ('int f(int x){return g(x);}int g(int x){return f(x);}','return f(1);'),
            ('int f(int x){return x;}','return 42;'),
            ('int f(int x){if(x){return x;}}','return f(1);'),
            ('int f(int x){return x;}','return f(1,2);'),
            ('int f(int x){return unknown;}','return f(1);'),
            ('int f(int x){int a[16]={1};int b[16]={2};int c[16]={3};int d[16]={4};return x;}','return f(1);'),
            ('int f(int x){if(x){return 1;}else{return 2;}return 3;}','return f(1);'),
        ):
            with self.subTest(h=h),self.assertRaises(ValueError):build(source(h,b))
    def test_actual_guest(self):
        with tempfile.TemporaryDirectory() as d:
            build_boot(d,program=True,api=True);p=Path(d)
            words=[int(line,16) for line in (p/'atlas_boot.hex').read_text().splitlines()]
            labels=first_pass((p/'atlas_boot.asm').read_text().splitlines());m=Guarded()
            for s,_,_ in success_cases():check(m,words,labels,build(s),api=True)
            for s in fault_cases():check(m,words,labels,build(s),api=True)
            for _,_,raw in corruptions():check(m,words,labels,raw,api=True)
            check(m,words,labels,build(cw('return 42;')),api=True)

if __name__=='__main__':unittest.main()

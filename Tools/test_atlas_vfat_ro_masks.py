#!/usr/bin/env python3
"""Independent regex oracle for the read-only FAT32 DIR mask dialect."""
import ctypes
import random
import re
import subprocess
import tempfile
from pathlib import Path
from test_atlas_vfat_virtual_kernel import SOURCES,ROOT

def oracle(name,mask):
    name=name.upper()
    if mask is None:return 1
    mask=mask.upper()
    def exact(pattern):
        expr=''.join('.*' if c=='*' else '.' if c=='?' else re.escape(c) for c in pattern)
        return re.fullmatch(expr,name) is not None
    return int(exact(mask) or ('.' not in name and mask.endswith('.*') and exact(mask[:-2])))

def main():
    with tempfile.TemporaryDirectory() as td:
        lib=Path(td)/'m.so';tools=ROOT/'Software/tools'
        subprocess.run(['cc','-D_FILE_OFFSET_BITS=64','-std=c11','-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(tools),*[str(tools/f'atlas_vfat_{x}.c') for x in SOURCES],'-lcrypto','-o',str(lib)],check=True)
        l=ctypes.CDLL(str(lib));f=l.atlas_vfat_ro_mask_match
        f.argtypes=[ctypes.c_char_p,ctypes.c_char_p];f.restype=ctypes.c_int
        def call(n,m):return f(n.encode(),None if m is None else m.encode())
        cases=0
        for n in ('WEXTLESS','W1.BAS','TEST1.C','TEST12.C','a','abcdefgh.abc','n_0-9'):
            for m in (None,'*','*.*','w*.*','*.bas','TEST?.C','?','**','a*.*','A.B','?*?','*.','*?.?','********************'):
                assert call(n,m)==oracle(n,m),(n,m);cases+=1
        for n,m in (('','*'),('../A','*'),('A/B','*'),('ASDFGHJKL','*'),('A.ABCD','*'),('A.','*'),('CON.TXT','*'),('COM1','*'),('NUL','*'),('A',''),('A','../*'),('A','A B'),('A','A\\B'),('A','X'*21),('A','ä*'),('A','[A]')):
            assert call(n,m)==-1,(n,m);cases+=1
        rng=random.Random(1601);alphabet='ABWXY012_-';maskchars=alphabet+'.*?'
        for _ in range(5000):
            n=''.join(rng.choice(alphabet) for _ in range(rng.randint(1,8)))
            if rng.randrange(2):n+='.'+''.join(rng.choice(alphabet) for _ in range(rng.randint(1,3)))
            if rng.randrange(2):n=n.lower()
            m=''.join(rng.choice(maskchars) for _ in range(rng.randint(1,20)))
            if rng.randrange(2):m=m.lower()
            assert call(n,m)==oracle(n,m),(n,m,call(n,m),oracle(n,m));cases+=1
        print('PASS',cases,'independent read-only FAT32 DIR mask checks')
if __name__=='__main__':main()

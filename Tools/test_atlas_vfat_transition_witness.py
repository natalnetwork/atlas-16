#!/usr/bin/env python3
"""Exact four-sector transition witness; only disposable synthetic FAT images."""
import argparse
import ctypes as C
import os
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
CLEAR,DIRTY,HARD_ERROR,INCONSISTENT,UNSUPPORTED,IO,INVALID,MATCH=range(8)
READ=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint64,C.c_void_p,C.c_size_t)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mkfs',type=Path);p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_clean_header.c')
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='atlas-transition-witness-') as td:
        d=Path(td);dll=d/'witness.so';img=d/'raw.img'
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC',str(a.source),'-o',str(dll)],check=True)
        lib=C.CDLL(str(dll));op=lib.atlas_vfat_transition_witness_open
        ck=lib.atlas_vfat_transition_witness_check;close=lib.atlas_vfat_transition_witness_close
        op.argtypes=[READ,C.c_void_p,C.c_uint64,C.c_uint32,C.POINTER(C.c_void_p)];op.restype=C.c_int
        ck.argtypes=[C.c_void_p,READ,C.c_void_p,C.c_int];ck.restype=C.c_int
        close.argtypes=[C.c_void_p];close.restype=None
        cases=0
        for ss,cap in [(512,64*1024*1024),(4096,512*1024*1024)]:
            with img.open('wb') as f:f.truncate(cap)
            subprocess.run([str(a.mkfs),'-F','32','-S',str(ss),'-s','1','-f','2',str(img)],check=True,stdout=subprocess.DEVNULL)
            with img.open('rb') as f:
                b=f.read(ss);res=struct.unpack_from('<H',b,14)[0];fs=struct.unpack_from('<I',b,36)[0];bk=struct.unpack_from('<H',b,50)[0]
                offsets=[0,bk*ss,res*ss,(res+fs)*ss]
                original={o:os.pread(f.fileno(),ss,o) for o in offsets}
            assert original[0][65]==0 and original[offsets[1]][65]==0
            data=dict(original);calls=[];fail=None
            @READ
            def read(ctx,off,dst,n):
                calls.append((off,n))
                if off==fail or off not in data or n!=ss:return 5
                C.memmove(dst,data[off],n);return 0
            def mutate(off,idx,mask):
                b=bytearray(data[off]);b[idx]^=mask;data[off]=bytes(b)
            def opened():
                calls.clear();w=C.c_void_p();assert op(read,None,cap,ss,C.byref(w))==CLEAR and w.value
                assert calls==[(o,ss) for o in offsets],calls
                return w
            w=opened();calls.clear();assert ck(w,read,None,0)==MATCH and len(calls)==4
            mutate(0,65,1);calls.clear();assert ck(w,read,None,1)==MATCH and len(calls)==4
            assert ck(w,read,None,1)==MATCH  # repeat observation
            data=dict(original);assert ck(w,read,None,0)==MATCH;close(w);cases+=4
            # Every one-bit alteration in the four full sectors, including
            # boot code/padding, is rejected except the exact expected dirty bit.
            for i,off in enumerate(offsets):
                for idx in range(ss):
                    for bit in (1,2,4,8,16,32,64,128):
                        if i==0 and idx==65 and bit==1:continue
                        data=dict(original);w=opened();mutate(0,65,1);mutate(off,idx,bit)
                        calls.clear();rc=ck(w,read,None,1)
                        assert rc==INCONSISTENT,(ss,i,idx,bit,rc)
                        assert len(calls)<=4
                        data=dict(original);calls.clear();assert ck(w,read,None,0)==INCONSISTENT and not calls
                        close(w);cases+=1
            for off in offsets:
                data=dict(original);w=opened();mutate(0,65,1);fail=off;calls.clear()
                assert ck(w,read,None,1)==IO and len(calls)<=4
                fail=None;calls.clear();assert ck(w,read,None,1)==IO and not calls;close(w);cases+=1
            data=dict(original);w=opened();calls.clear();assert ck(w,read,None,1)==INCONSISTENT;close(w);cases+=1
            data=dict(original);w=opened();mutate(0,65,1);assert ck(w,read,None,0)==INCONSISTENT;close(w);cases+=1
            data=dict(original);w=opened();calls.clear();assert ck(w,read,None,2)==INVALID and not calls;close(w);cases+=1
            data=dict(original);mutate(0,65,1);w=C.c_void_p(1)
            assert op(read,None,cap,ss,C.byref(w))==DIRTY and not w.value;cases+=1
            data=dict(original);mutate(offsets[2],7,4);w=C.c_void_p(1)
            assert op(read,None,cap,ss,C.byref(w))==HARD_ERROR and not w.value;cases+=1
            data=dict(original);fail=0;w=C.c_void_p(1)
            assert op(read,None,cap,ss,C.byref(w))==IO and not w.value;fail=None;cases+=1
        print(f'PASS {cases} exact baseline/staged/rollback witnesses and sticky failure cases at 512/4096 bytes; no media writes')
if __name__=='__main__':main()

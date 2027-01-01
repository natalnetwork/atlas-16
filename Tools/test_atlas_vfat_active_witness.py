#!/usr/bin/env python3
"""Active FAT32 witness allows allocated-cluster changes, not identity/status drift."""
import argparse
import ctypes as C
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from test_atlas_vfat_transition_witness import READ,CLEAR,INCONSISTENT,IO,INVALID,MATCH
ROOT=Path(__file__).resolve().parents[1]
ACTIVE=8

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mkfs',type=Path);p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_clean_header.c');a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='atlas-active-witness-') as td:
  d=Path(td);dll=d/'witness.so';img=d/'raw.img'
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC',str(a.source),'-o',str(dll)],check=True)
  lib=C.CDLL(str(dll));ptr=C.c_void_p
  op=lib.atlas_vfat_transition_witness_open;op.argtypes=[READ,ptr,C.c_uint64,C.c_uint32,C.POINTER(ptr)];op.restype=C.c_int
  begin=lib.atlas_vfat_transition_witness_begin_active;begin.argtypes=[ptr,READ,ptr];begin.restype=C.c_int
  active=lib.atlas_vfat_transition_witness_check_active;active.argtypes=[ptr,READ,ptr,C.c_int];active.restype=C.c_int
  strict=lib.atlas_vfat_transition_witness_check;strict.argtypes=active.argtypes;strict.restype=C.c_int
  close=lib.atlas_vfat_transition_witness_close;close.argtypes=[ptr];close.restype=None
  cases=0
  for ss,cap in [(512,64*1024*1024),(4096,512*1024*1024)]:
   with img.open('wb') as f:f.truncate(cap)
   subprocess.run([str(a.mkfs),'-F','32','-S',str(ss),'-s','1','-f','2',str(img)],check=True,stdout=subprocess.DEVNULL)
   with img.open('rb') as f:
    b=f.read(ss);res=struct.unpack_from('<H',b,14)[0];fs=struct.unpack_from('<I',b,36)[0];bk=struct.unpack_from('<H',b,50)[0]
    offsets=[0,bk*ss,res*ss,(res+fs)*ss];original={o:os.pread(f.fileno(),ss,o) for o in offsets}
   data=dict(original);calls=[];fail=None
   @READ
   def reader(ctx,off,dst,n):
    calls.append((off,n))
    if n!=ss or off not in data or off==fail:return 5
    C.memmove(dst,data[off],n);return 0
   def change(off,i,bit):
    b=bytearray(data[off]);b[i]^=bit;data[off]=bytes(b)
   def opened():
    nonlocal data
    data=dict(original);calls.clear();w=ptr();assert op(reader,None,cap,ss,C.byref(w))==CLEAR and w.value
    change(0,65,1);calls.clear();return w
   def enabled():
    w=opened();assert begin(w,reader,None)==MATCH and len(calls)==4;calls.clear();return w
   w=opened();assert active(w,reader,None,1)==INVALID and not calls;close(w);cases+=1
   w=opened();change(offsets[2],8,1);assert begin(w,reader,None)==INCONSISTENT;close(w);cases+=1
   w=enabled();assert begin(w,reader,None)==INVALID;close(w);cases+=1
   w=enabled();assert strict(w,reader,None,1)==INVALID;close(w);cases+=1
   w=enabled();assert active(w,reader,None,1)==ACTIVE
   # Ordinary allocation changes, even divergent FAT copies during a
   # transaction, are not treated as boot-identity drift. Full fsck and
   # guarded data verification remain independent acceptance gates.
   for off in offsets[2:]:
    for i in range(8,ss):
     change(off,i,1)
    assert active(w,reader,None,1)==ACTIVE;cases+=1
   change(0,65,1);assert active(w,reader,None,0)==ACTIVE;cases+=1
   assert active(w,reader,None,0)==ACTIVE;cases+=1
   change(0,65,1);calls.clear();assert active(w,reader,None,1)==INVALID and not calls;close(w);cases+=1
   for i,off in enumerate(offsets):
    for idx in range(ss if i<2 else 8):
     for bit in (1,2,4,8,16,32,64,128):
      w=enabled();change(off,idx,bit);assert active(w,reader,None,1)==INCONSISTENT,(ss,i,idx,bit)
      data=dict(original);calls.clear();assert active(w,reader,None,0)==INCONSISTENT and not calls
      close(w);cases+=1
   for off in offsets:
    w=enabled();fail=off;assert active(w,reader,None,1)==IO;fail=None;calls.clear();assert active(w,reader,None,1)==IO and not calls;close(w);cases+=1
  print(f'PASS {cases} active FAT32 witness cases, exact geometry/reserved bits, bounded reads, sticky sequencing; no media writes')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Read-only redacted status through an independently admitted journal witness."""
import ctypes as C,errno,fcntl,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_intent import ROOT,Intent,record,MARKER,OK,INVALID,CORRUPT,GUARD,P
from test_atlas_vfat_new_intent import NewIntent
BUSY,LOST,NOT_FOUND=2,3,9
class Status(C.Structure):
    _fields_=[('version',C.c_uint32),('code',C.c_uint32),('profile',C.c_uint32),('flags',C.c_uint32)]
def main():
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);base=ROOT/'Software/tools';so=d/'a.so'
    sources=[base/'atlas_vfat_intent.c',base/'atlas_file_mount_witness.c']
    candidate=base/'atlas_vfat_retained_status.c'
    if candidate.exists():sources.append(candidate)
    subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC',*map(str,sources),'-lcrypto','-o',str(so)],check=True)
    l=C.CDLL(str(so));observe=getattr(l,'atlas_vfat_retained_status_observe',None);assert observe,'missing admitted redacted retained status'
    observe.argtypes=[P,C.c_int,C.POINTER(Status)];observe.restype=C.c_int
    op=l.atlas_mount_witness_open;op.argtypes=[C.c_char_p,C.POINTER(P)];op.restype=C.c_int
    close=l.atlas_mount_witness_close;close.argtypes=[P]
    guard=GUARD(('atlas_mount_witness_guard',l))
    write=l.atlas_vfat_intent_create_guarded;write.argtypes=[C.c_int,GUARD,P,C.POINTER(Intent)];write.restype=C.c_int
    newwrite=l.atlas_vfat_new_intent_create_guarded;newwrite.argtypes=[C.c_int,GUARD,P,C.POINTER(NewIntent)];newwrite.restype=C.c_int
    def scope(n):
        p=d/n;p.mkdir(mode=0o700);w=P();assert op(os.fsencode(p),C.byref(w))==0
        fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);return p,w,fd
    def call(w,fd,expected,profile=0):
        s=Status();C.memset(C.byref(s),0xff,C.sizeof(s));assert observe(w,fd,C.byref(s))==expected
        assert (s.version,s.code,s.profile,s.flags)==(1,expected,profile,3|(4 if expected==OK else 0))
        assert C.sizeof(s)==16
    p,w,fd=scope('replace')
    call(w,fd,NOT_FOUND)
    i=record();assert write(fd,guard,w,C.byref(i))==OK
    marker=p/MARKER;before=marker.read_bytes();st=marker.stat()
    call(w,fd,OK,1);assert marker.read_bytes()==before and marker.stat().st_mtime_ns==st.st_mtime_ns
    lock=os.open(p,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);call(w,fd,BUSY);os.close(lock)
    call(None,fd,INVALID)
    call(w,-1,INVALID)
    # Valid different directory must not be silently admitted; loss sticks.
    q,x,other=scope('other');call(w,other,LOST);call(w,fd,LOST)
    close(w);os.close(fd);close(x);os.close(other)
    p,w,fd=scope('create');n=NewIntent();n.transaction[:]=i.transaction;n.volume_receipt[:]=i.volume_receipt;n.name=i.name;n.new_content.size=i.new_content.size;n.new_content.digest[:]=i.new_content.digest
    assert newwrite(fd,guard,w,C.byref(n))==OK
    marker=p/MARKER;raw=marker.read_bytes()
    call(w,fd,OK,2);assert marker.read_bytes()==raw
    marker.write_bytes(raw[:-1]+bytes([raw[-1]^1]));call(w,fd,CORRUPT)
    marker.write_bytes(raw);call(w,fd,OK,2)
    p.rename(d/'moved');p.mkdir(mode=0o700);call(w,fd,LOST);p.rmdir();(d/'moved').rename(p);call(w,fd,LOST)
    close(w);os.close(fd)
 print('PASS admitted internal read-only status, 12 observation cases; no identifiers or retry authority emitted')
if __name__=='__main__':main()

"""Inject Linux syscall errors into the actual exchange implementation.
All bytes go only to disposable regular files; nothing is mounted.
"""
import argparse
import ctypes as C
import errno
import os
from pathlib import Path
import subprocess
import tempfile
from test_atlas_vfat_exchange import (
    ROOT, P, GUARD, Result, OK, LOST, IO, UNKNOWN, RECOVERY, UNSUPPORTED, TEMP
)

WRAPPERS=r'''
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stddef.h>
#include <sys/types.h>
#include <sys/syscall.h>
#include <unistd.h>
/* Counters and failures belong to the test library, not the backend. */
static int kind,when,err,repeats,mode,seen;
void set_fault(int k,int n,int e,int rep,int m){kind=k;when=n;err=e;repeats=rep;mode=m;seen=0;}
int calls(void){return seen;}
static int fault(int k){
    if(k!=kind)return 0;
    seen++;
    return seen>=when&&seen-when<repeats;
}
/* Enforce the production requirement that existing data objects are
 * type-checked through O_PATH before any readable descriptor is opened. */
int __real_openat(int,const char *,int,...);
int __wrap_openat(int dir,const char *name,int flags,...){
    if(flags&O_CREAT){
        va_list ap;va_start(ap,flags);int mode=va_arg(ap,int);va_end(ap);
        return __real_openat(dir,name,flags,mode);
    }
    if(!(flags&O_PATH)&&!(flags&O_DIRECTORY)){errno=EPERM;return -1;}
    return __real_openat(dir,name,flags);
}
int __real_fsync(int);
int __wrap_fsync(int fd){if(fault(1)){errno=err;return -1;}return __real_fsync(fd);}
int __real_syncfs(int);
int __wrap_syncfs(int fd){if(fault(2)){errno=err;return -1;}return __real_syncfs(fd);}
ssize_t __real_write(int,const void *,size_t);
ssize_t __wrap_write(int fd,const void *p,size_t n){
    if(fault(3)){if(mode&&n>1)return __real_write(fd,p,n/2);errno=err;return -1;}
    return __real_write(fd,p,n);
}
ssize_t __real_pread(int,void *,size_t,off_t);
ssize_t __wrap_pread(int fd,void *p,size_t n,off_t at){
    if(fault(4)){if(mode&&n>1)return __real_pread(fd,p,n/2,at);errno=err;return -1;}
    return __real_pread(fd,p,n,at);
}
long __real_syscall(long,...);
long __wrap_syscall(long nr,...){
    if(nr!=SYS_renameat2){errno=ENOSYS;return -1;}
    va_list ap;va_start(ap,nr);int a=va_arg(ap,int);const char *b=va_arg(ap,const char *);
    int c=va_arg(ap,int);const char *d=va_arg(ap,const char *);unsigned e=va_arg(ap,unsigned);va_end(ap);
    if(fault(5)){errno=err;return -1;}
    return __real_syscall(nr,a,b,c,d,e);
}
'''
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_vfat_exchange.c")
    a=parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);w=d/"faults.c";w.write_text(WRAPPERS);so=d/"faults.so"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-fPIC","-shared",
            "-I"+str(ROOT/"Software/tools"),str(a.source),
            str(ROOT/"Software/tools/atlas_vfat_mount.c"),str(w),
            *["-Wl,--wrap="+n for n in ("fsync","syncfs","write","pread","syscall","openat")],
            "-o",str(so)],check=True)
        l=C.CDLL(str(so));openw=l.atlas_vfat_exchange_open_guarded
        openw.argtypes=[C.c_int,GUARD,P,C.POINTER(P)];openw.restype=Result
        create=l.atlas_vfat_exchange_create;create.argtypes=[P,C.c_char_p,P,C.c_size_t];create.restype=Result
        read=l.atlas_vfat_exchange_read;read.argtypes=[P,C.c_char_p,P,C.c_size_t,C.POINTER(C.c_size_t)];read.restype=Result
        close=l.atlas_vfat_exchange_close;close.argtypes=[P];close.restype=None
        l.set_fault.argtypes=[C.c_int]*5;l.set_fault.restype=None
        l.calls.restype=C.c_int
        data=b"0123456789"*101
        @GUARD
        def guard(_,fd):
            try:os.fstat(fd);return 0
            except OSError:return errno.ESTALE
        # Failure before rename preserves existing namespace; failure after
        # rename must fence the session and report publication uncertainty.
        cases=[
            ("stage-fsync",1,1,errno.EIO,1,0,IO,False,False),
            ("final-fsync",1,2,errno.EIO,1,0,UNKNOWN,True,False),
            ("final-syncfs",2,1,errno.EIO,1,0,UNKNOWN,True,False),
            ("write-eio",3,1,errno.EIO,1,0,IO,False,False),
            ("write-enospc",3,1,errno.ENOSPC,1,0,11,False,False),
            ("pread-stage-eio",4,1,errno.EIO,1,0,IO,False,False),
            ("pread-final-eio",4,2,errno.EIO,1,0,UNKNOWN,True,False),
            ("rename-unsupported",5,1,errno.EOPNOTSUPP,1,0,UNSUPPORTED,False,False),
            ("rename-uncertain",5,1,errno.EIO,1,0,UNKNOWN,False,True),
            ("write-short",3,1,0,1,1,OK,True,False),
            ("read-short",4,1,0,1,1,OK,True,False),
            ("write-eintr-then-succeed",3,1,errno.EINTR,7,0,OK,True,False),
            ("read-eintr-then-succeed",4,1,errno.EINTR,7,0,OK,True,False),
            ("write-eintr-bounded",3,1,errno.EINTR,100,0,IO,False,False),
            ("read-eintr-bounded",4,1,errno.EINTR,100,0,IO,False,False),
        ]
        for name,k,n,e,rep,mode,expected,published,staged in cases:
            root=d/name;root.mkdir();(root/"KEEP").write_bytes(b"original")
            fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);v=P()
            l.set_fault(0,0,0,0,0)
            assert openw(fd,guard,None,C.byref(v)).code==OK
            l.set_fault(k,n,e,rep,mode)
            res=create(v,b"NEW.BIN",data,len(data));observed=l.calls()
            assert res.code==expected,(name,res.code,expected,res.error,res.phase)
            assert (root/"KEEP").read_bytes()==b"original"
            assert (root/"NEW.BIN").exists()==published
            assert (root/TEMP).exists()==staged
            if published: assert (root/"NEW.BIN").read_bytes()==data
            if "bounded" in name: assert observed==8,(name,observed)
            l.set_fault(0,0,0,0,0)
            if expected==UNKNOWN: assert create(v,b"AFTER",b"a",1).code==LOST
            close(v);os.close(fd)
        # Test that a failed read returns no partial output to the client.
        root=d/"read-client";root.mkdir();(root/"DATA").write_bytes(data)
        fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);v=P()
        assert openw(fd,guard,None,C.byref(v)).code==OK
        l.set_fault(4,1,errno.EIO,1,0);count=C.c_size_t(42);buf=C.create_string_buffer(b"?"*len(data),len(data))
        res=read(v,b"DATA",buf,len(data),C.byref(count))
        assert res.code==IO and count.value==0 and buf.raw==b"?"*len(data)
        close(v);os.close(fd)
        print(f"PASS {len(cases)+1} actual syscall-injection cases: publication/flush errors, short IO, bounded EINTR, no partial read")
if __name__=="__main__":main()

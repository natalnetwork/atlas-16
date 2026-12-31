"""Actual guarded ordinary-file exchange + release state machine.
The test-only mount provider and proc mountinfo stream are synthetic.
No real mount, unmount, USB, block device or privileged operation.
"""
import argparse,ctypes as C,errno,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import P,Result,OK,LOST,UNKNOWN,RECOVERY,INVALID
ROOT=Path(__file__).resolve().parents[1]
PRESENT,ABSENT,ALIAS,PATH_CONFLICT,IDENTITY_CHANGED,UNAVAILABLE,NAMESPACE_CHANGED,NOT_PREPARED,INVALID_EVIDENCE=range(9)
BUSY=13
READY=C.CFUNCTYPE(C.c_int,P)
FIXTURE=r'''
#define _GNU_SOURCE
#include "atlas_vfat_release_internal.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
/* Trusted test-only mount provider. It does NOT prove vfat. */
struct atlas_vfat_mount { int fd; uint32_t admission; struct stat original; char path[PATH_MAX]; };
static char evidence[PATH_MAX];
static int fail_sync;
static uint32_t next_admission=1;
void fixture_set_evidence(const char *p){assert(strlen(p)<sizeof evidence);strcpy(evidence,p);}
void fixture_fail_sync(int value){fail_sync=value;}
int __real_open(const char *,int,...);
int __wrap_open(const char *p,int flags,...){
    if(!strcmp(p,"/proc/self/mountinfo"))return __real_open(evidence,flags);
    if(flags&O_CREAT){va_list ap;va_start(ap,flags);int mode=va_arg(ap,int);va_end(ap);return __real_open(p,flags,mode);}
    return __real_open(p,flags);
}
int __real_fsync(int);
int __wrap_fsync(int fd){if(fail_sync){fail_sync=0;errno=EIO;return -1;}return __real_fsync(fd);}
atlas_vfat_mount *fixture_mount(const char *p){
    atlas_vfat_mount *m=calloc(1,sizeof *m);assert(m&&strlen(p)<sizeof m->path);strcpy(m->path,p);
    m->admission=next_admission++;m->fd=__real_open(p,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(m->fd>=0&&!fstat(m->fd,&m->original));return m;
}
int atlas_vfat_mount_check(atlas_vfat_mount *m){
    struct stat s;
    if(!m||stat(m->path,&s)||s.st_dev!=m->original.st_dev||s.st_ino!=m->original.st_ino)return AVM_CHANGED;
    return AVM_OK;
}
int atlas_vfat_mount_dup_fd(atlas_vfat_mount *m){return atlas_vfat_mount_check(m)==AVM_OK?fcntl(m->fd,F_DUPFD_CLOEXEC,3):-1;}
int atlas_vfat_mount_guard(void *ctx,int fd){
    atlas_vfat_mount *m=ctx;struct stat s;
    return atlas_vfat_mount_check(m)!=AVM_OK||fstat(fd,&s)||s.st_ino!=m->original.st_ino||s.st_dev!=m->original.st_dev?ESTALE:0;
}
void atlas_vfat_mount_close(atlas_vfat_mount *m){if(m){close(m->fd);free(m);}}
int atlas_vfat_mount_release_identity(atlas_vfat_mount *m,atlas_vfat_release *r){
    struct stat ns;if(atlas_vfat_mount_check(m)!=AVM_OK||stat("/proc/self/ns/mnt",&ns))return AVM_CHANGED;
    memset(r,0,sizeof *r);r->ns_fd=-1;r->id=42;r->admission=m->admission;r->major=8;r->minor=17;r->ns_dev=ns.st_dev;r->ns_ino=ns.st_ino;strcpy(r->path,m->path);return AVM_OK;
}
void fixture_change_namespace(atlas_vfat_release *ticket){ticket->ns_ino^=1;}
'''
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_vfat_release.c");a=parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);f=d/"fixture.c";f.write_text(FIXTURE);lib=d/"lifecycle.so";tools=ROOT/"Software/tools"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-fPIC","-shared","-I"+str(tools),str(f),str(a.source),
                        str(tools/"atlas_vfat_exchange.c"),"-Wl,--wrap=open","-Wl,--wrap=fsync","-o",str(lib)],check=True)
        l=C.CDLL(str(lib))
        sigs={
            "fixture_mount":([C.c_char_p],P),"fixture_set_evidence":([C.c_char_p],None),"fixture_fail_sync":([C.c_int],None),
            "fixture_change_namespace":([P],None),
            "atlas_vfat_exchange_open":([P,C.POINTER(P)],Result),"atlas_vfat_exchange_create":([P,C.c_char_p,P,C.c_size_t],Result),
            "atlas_vfat_exchange_prepare_release":([C.POINTER(P),C.POINTER(P),READY,P,C.POINTER(P)],Result),
            "atlas_vfat_release_observe":([P],C.c_int),"atlas_vfat_release_precheck":([P],C.c_int),
            "atlas_vfat_release_close":([P],None),"atlas_vfat_exchange_close":([P],None),"atlas_vfat_mount_close":([P],None)
        }
        for n,(args,restype) in sigs.items():
            fn=getattr(l,n);fn.argtypes=args;fn.restype=restype
        baseline=b"19 12 0:34 / / rw - overlay overlay rw\n"
        class Volume:
            def __init__(self,name):
                self.root=d/name;self.root.mkdir();self.evidence=d/(name+".txt")
                self.record=b"42 19 8:17 / "+os.fsencode(self.root)+b" rw,nosuid,nodev,noexec - vfat /dev/sdb1 rw\n"
                self.feed(baseline+self.record)
                self.mount=P(l.fixture_mount(os.fsencode(self.root)));self.exchange=P();self.ticket=P()
                assert l.atlas_vfat_exchange_open(self.mount,C.byref(self.exchange)).code==OK
                self.ready_calls=0;self.on_ready=lambda _:1
                @READY
                def ready(_):self.ready_calls+=1;return self.on_ready(self.ready_calls)
                self.ready=ready
            def feed(self,raw):
                self.evidence.write_bytes(raw);l.fixture_set_evidence(os.fsencode(self.evidence))
            def prep(self,expected):
                r=l.atlas_vfat_exchange_prepare_release(C.byref(self.mount),C.byref(self.exchange),self.ready,None,C.byref(self.ticket))
                assert r.code==expected,(r.code,expected,r.error)
                assert bool(self.ticket)==(expected==OK)
                assert bool(self.mount)==(expected!=OK) and bool(self.exchange)==(expected!=OK)
            def create(self,name,data,expected=OK):
                assert l.atlas_vfat_exchange_create(self.exchange,name,data,len(data)).code==expected
            def close(self):
                if self.ticket:l.atlas_vfat_release_close(self.ticket)
                if self.exchange:l.atlas_vfat_exchange_close(self.exchange)
                if self.mount:l.atlas_vfat_mount_close(self.mount)
        v=Volume("happy");v.create(b"KEEP.TXT",b"data");v.prep(OK)
        assert v.ready_calls==2 and (v.root/"KEEP.TXT").read_bytes()==b"data"
        assert l.atlas_vfat_release_precheck(v.ticket)==PRESENT
        v.feed(baseline);assert l.atlas_vfat_release_observe(v.ticket)==ABSENT
        v.feed(baseline+v.record.replace(b"42 19",b"44 19").replace(os.fsencode(v.root),b"/other"))
        assert l.atlas_vfat_release_observe(v.ticket)==ALIAS
        v.feed(baseline+v.record.replace(b"42 19",b"44 19").replace(b"8:17",b"8:18"))
        assert l.atlas_vfat_release_observe(v.ticket)==PATH_CONFLICT
        v.feed(baseline+b"malformed\n");assert l.atlas_vfat_release_observe(v.ticket)==UNAVAILABLE
        v.feed(baseline);l.fixture_change_namespace(v.ticket);assert l.atlas_vfat_release_observe(v.ticket)==NAMESPACE_CHANGED
        v.close()
        v=Volume("busy-before");v.on_ready=lambda _:0;v.prep(BUSY);assert v.ready_calls==1
        v.create(b"NEW.TXT",b"x");v.close()
        v=Volume("busy-after");v.on_ready=lambda n:1 if n==1 else 0;v.prep(UNKNOWN);assert v.ready_calls==2
        v.create(b"NEW.TXT",b"x",LOST);v.close()
        v=Volume("alias-before");v.feed(baseline+v.record+v.record.replace(b"42 19",b"44 19").replace(os.fsencode(v.root),b"/other"))
        v.prep(RECOVERY);assert v.ready_calls==1;v.close()
        v=Volume("alias-after");v.create(b"KEEP.TXT",b"x")
        def late_alias(n):
            if n==2:v.feed(baseline+v.record+v.record.replace(b"42 19",b"44 19").replace(os.fsencode(v.root),b"/other"))
            return 1
        v.on_ready=late_alias;v.prep(UNKNOWN);assert (v.root/"KEEP.TXT").read_bytes()==b"x";v.close()
        v=Volume("temp");(v.root/"ATLASNEW.TMP").write_bytes(b"retain")
        v.prep(RECOVERY);assert (v.root/"ATLASNEW.TMP").read_bytes()==b"retain";v.close()
        v=Volume("mount-loss-after");v.create(b"KEEP.TXT",b"original")
        def lost(n):
            if n==2:
                v.root.rename(v.root.with_suffix(".old"));v.root.mkdir()
            return 1
        v.on_ready=lost;v.prep(UNKNOWN)
        assert not list(v.root.iterdir()) and (v.root.with_suffix(".old")/"KEEP.TXT").read_bytes()==b"original"
        v.close()
        v=Volume("failed-sync");l.fixture_fail_sync(1);v.prep(UNKNOWN);assert v.ready_calls==1
        v.create(b"NEW.TXT",b"x",LOST);v.close()
        v=Volume("wrong-pair");other=Volume("other")
        x=P(v.exchange.value);m=P(other.mount.value);ticket=P()
        r=l.atlas_vfat_exchange_prepare_release(C.byref(m),C.byref(x),v.ready,None,C.byref(ticket))
        assert r.code==INVALID and m.value==other.mount.value
        assert x.value==v.exchange.value and not ticket and v.ready_calls==0
        v.close();other.close()
        print("PASS 9 release lifecycle groups on real disposable POSIX files with synthetic mount evidence; no physical eject")
if __name__=="__main__":main()

"""Privileged adapter contract using real POSIX fixture paths, synthetic
kernel state, a test-only trust provider and a wrapped umount2. The real
system call is never executed, even in a failing test.
"""
import argparse, ctypes as C, errno, os, subprocess, tempfile
from pathlib import Path
from test_atlas_vfat_device_scope import FIXTURE, READY, P, Result, OK, PRESENT, ABSENT, BUSY, NOT_PREPARED
ROOT=Path(__file__).resolve().parents[1]
DONE, REFUSED, UBUSY, UNCERTAIN, ATTEMPTED, NOT_READY=range(6)
EXT=r'''
#include "atlas_vfat_unmount_admin.h"
#include <sys/mount.h>
struct atlas_vfat_admin_guard {int held;};
static struct atlas_vfat_admin_guard guard;
static int calls,sys_error,post_kind,path_bad,uid_bad,lose_guard,drop_guard_at;
static unsigned guard_calls;
static int deny_fresh,late_sibling;
static char mount_path[PATH_MAX];
static const char root_row[]="19 12 0:34 / / rw - overlay overlay rw\n";
static const char sibling_row[]="43 19 8:18 / /sibling rw - ext4 /dev/sdb2 rw\n";
void fixture_unmount_config(const char *p,int error,int post,int bad,int uid,int lost,int drop){
    assert(strlen(p)<sizeof mount_path);strcpy(mount_path,p);
    calls=0;sys_error=error;post_kind=post;path_bad=bad;uid_bad=uid;lose_guard=lost;drop_guard_at=drop;guard_calls=0;guard.held=1;deny_fresh=0;late_sibling=0;
}
void fixture_guard_set(int held){guard.held=held;}
void fixture_deny_fresh(int v){deny_fresh=v;}
void fixture_late_sibling(int v){late_sibling=v;}
const atlas_vfat_admin_guard *fixture_guard(void){return &guard;}
int fixture_unmount_calls(void){return calls;}
int atlas_vfat_admin_guard_held(const atlas_vfat_admin_guard *g,const atlas_vfat_release *ticket){
    assert(ticket);guard_calls++;
    if(drop_guard_at&&(int)guard_calls>=drop_guard_at)guard.held=0;
    if(late_sibling&&guard_calls==2){
        int fd=__real_open(evidence,O_WRONLY|O_APPEND|O_CLOEXEC);assert(fd>=0);
        assert(write(fd,sibling_row,sizeof sibling_row-1)==sizeof sibling_row-1);
        close(fd);
    }
    return g==&guard&&g->held;
}
int __wrap_umount2(const char *path,int flags){
    ++calls;
    assert(!strcmp(path,mount_path)&&flags==UMOUNT_NOFOLLOW);
    if(post_kind){
        int fd=__real_open(evidence,O_WRONLY|O_TRUNC|O_CLOEXEC);assert(fd>=0);
        assert(write(fd,root_row,sizeof root_row-1)==sizeof root_row-1);
        if(post_kind==2)assert(write(fd,sibling_row,sizeof sibling_row-1)==sizeof sibling_row-1);
        close(fd);
    }
    if(lose_guard)guard.held=0;
    if(sys_error){errno=sys_error;return -1;}return 0;
}
/* Real fstat/directory descriptors; the test only substitutes ownership
 * for the virtual broker path. Actual writable /tmp is not approved. */
int __real_fstat(int,struct stat *);
int __wrap_fstat(int fd,struct stat *s){
    int rc=__real_fstat(fd,s);char path[PATH_MAX],n[64];
    snprintf(n,sizeof n,"/proc/self/fd/%d",fd);
    ssize_t len=readlink(n,path,sizeof path-1);
    if(!rc&&len>=0&&S_ISDIR(s->st_mode)){
        path[len]=0;size_t l=strlen(path);
        if(!strcmp(path,"/")||(!strncmp(mount_path,path,l)&&mount_path[l]=='/')){
            s->st_uid=0;s->st_mode&=~(S_IWGRP|S_IWOTH);
            if(path_bad&&!strcmp(path,"/tmp"))s->st_mode|=S_IWOTH;
        }
    }
    return rc;
}
uid_t __wrap_geteuid(void){return uid_bad?1000:0;}
/* Fresh original mount check before unmount, test-only provider. */
int atlas_vfat_mount_open(const char *p,uint64_t id,uint32_t major,uint32_t minor,atlas_vfat_mount **out){
    *out=NULL;
    if(deny_fresh||strcmp(p,mount_path)||id!=42||major!=8||minor!=17)return AVM_CHANGED;
    *out=fixture_mount(p);return AVM_OK;
}
'''
class UResult(C.Structure):_fields_=[("code",C.c_int),("error",C.c_int),("observation",C.c_int)]
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_vfat_unmount_admin.c");a=parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);h=d/"fixture.c";h.write_text(FIXTURE+EXT);lib=d/"admin.so";tools=ROOT/"Software/tools"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-fPIC","-shared","-I"+str(tools),str(h),str(a.source),
            str(tools/"atlas_vfat_device_scope.c"),str(tools/"atlas_vfat_release.c"),str(tools/"atlas_vfat_exchange.c"),
            "-Wl,--wrap=open","-Wl,--wrap=fsync","-Wl,--wrap=fstatfs","-Wl,--wrap=fstat","-Wl,--wrap=geteuid","-Wl,--wrap=umount2","-o",str(lib)],check=True)
        l=C.CDLL(str(lib))
        sigs={
            "fixture_mount":([C.c_char_p],P),"fixture_set_evidence":([C.c_char_p],None),"fixture_set_sysfs":([C.c_char_p,C.c_char_p],None),
            "fixture_unmount_config":([C.c_char_p]+[C.c_int]*6,None),"fixture_guard_set":([C.c_int],None),"fixture_guard":([],P),"fixture_unmount_calls":([],C.c_int),"fixture_deny_fresh":([C.c_int],None),"fixture_late_sibling":([C.c_int],None),
            "atlas_vfat_exchange_open":([P,C.POINTER(P)],Result),"atlas_vfat_exchange_prepare_release":([C.POINTER(P),C.POINTER(P),READY,P,C.POINTER(P)],Result),
            "atlas_vfat_release_close":([P],None),"atlas_vfat_device_scope_open":([P,C.POINTER(P)],C.c_int),"atlas_vfat_device_scope_close":([P],None),
            "atlas_vfat_unmount_admin":([P,P,P],UResult)
        }
        for n,(args,restype) in sigs.items():
            f=getattr(l,n);f.argtypes=args;f.restype=restype
        base=b"19 12 0:34 / / rw - overlay overlay rw\n"
        header=b"Filename Type Size Used Priority\n"
        class Volume:
            def __init__(self,name,*,error=0,post=1,bad=0,uid=0,lost=0,drop=0):
                self.root=d/name;self.root.mkdir();sy=d/(name+"-sys");sy.mkdir()
                dev=sy/"dev"/"block";dev.mkdir(parents=True)
                disk=sy/"devices"/"block"/"sdb";disk.mkdir(parents=True)
                def attr(p,n,v):(p/n).write_text(v+"\n")
                attr(disk,"dev","8:16");attr(disk,"diskseq","555");attr(disk,"size","4096")
                (disk/"holders").mkdir();(disk/"slaves").mkdir();(dev/"8:16").symlink_to(disk)
                for no in (1,2):
                    p=disk/f"sdb{no}";p.mkdir();attr(p,"dev",f"8:{16+no}");attr(p,"partition",str(no));attr(p,"start",str(no*100));attr(p,"size","100");(p/"holders").mkdir();(dev/f"8:{16+no}").symlink_to(p)
                swap=d/(name+"-swap");swap.write_bytes(header)
                self.evidence=d/(name+"-mountinfo");self.record=b"42 19 8:17 / "+os.fsencode(self.root)+b" rw,nosuid,nodev,noexec - vfat /dev/sdb1 rw\n"
                self.feed(base+self.record);l.fixture_set_sysfs(os.fsencode(sy),os.fsencode(swap))
                l.fixture_unmount_config(os.fsencode(self.root),error,post,bad,uid,lost,drop)
                m=P(l.fixture_mount(os.fsencode(self.root)));x=P();self.ticket=P();self.scope=P()
                assert l.atlas_vfat_exchange_open(m,C.byref(x)).code==OK
                assert l.atlas_vfat_device_scope_open(m,C.byref(self.scope))==PRESENT
                ready=READY(lambda _:1)
                assert l.atlas_vfat_exchange_prepare_release(C.byref(m),C.byref(x),ready,None,C.byref(self.ticket)).code==OK
            def feed(self,data):self.evidence.write_bytes(data);l.fixture_set_evidence(os.fsencode(self.evidence))
            def execute(self,expect,calls,guard=True,observation=None):
                r=l.atlas_vfat_unmount_admin(self.ticket,self.scope,l.fixture_guard() if guard else None)
                assert (r.code,l.fixture_unmount_calls())==(expect,calls),(r.code,r.error,r.observation,expect,calls,l.fixture_unmount_calls())
                if observation is not None:assert r.observation==observation,(r.observation,observation)
                return r
            def close(self):l.atlas_vfat_device_scope_close(self.scope);l.atlas_vfat_release_close(self.ticket)
        v=Volume("happy");v.execute(DONE,1,observation=ABSENT);v.execute(ATTEMPTED,1);v.close()
        v=Volume("no-guard");v.execute(REFUSED,0,False);v.close()
        v=Volume("unheld-guard");l.fixture_guard_set(0);v.execute(REFUSED,0);v.close()
        v=Volume("fresh-mount-lost");l.fixture_deny_fresh(1);v.execute(REFUSED,0);v.close()
        v=Volume("late-sibling");l.fixture_late_sibling(1);v.execute(REFUSED,0,observation=BUSY);v.close()
        v=Volume("not-root",uid=1);v.execute(REFUSED,0);v.close()
        v=Volume("guard-lost-before",drop=2);v.execute(REFUSED,0);v.close()
        v=Volume("unsafe-ancestor",bad=1);v.execute(REFUSED,0);v.close()
        v=Volume("symlink-path");old=v.root.with_suffix(".old");v.root.rename(old);v.root.symlink_to(old,target_is_directory=True);v.execute(REFUSED,0);v.close()
        v=Volume("already-absent");v.feed(base);v.execute(REFUSED,0,observation=ABSENT);v.close()
        v=Volume("busy-other");v.feed(base+v.record+b"43 19 8:18 / /sibling rw - ext4 /dev/sdb2 rw\n");v.execute(REFUSED,0,observation=BUSY);v.close()
        v=Volume("busy-kernel",error=errno.EBUSY,post=0);assert v.execute(UBUSY,1,observation=PRESENT).error==errno.EBUSY;v.execute(ATTEMPTED,1);v.close()
        v=Volume("interrupt",error=errno.EINTR,post=0);assert v.execute(UNCERTAIN,1,observation=PRESENT).error==errno.EINTR;v.execute(ATTEMPTED,1);v.close()
        v=Volume("success-but-present",post=0);v.execute(UNCERTAIN,1,observation=PRESENT);v.close()
        v=Volume("success-but-sibling",post=2);v.execute(UNCERTAIN,1,observation=BUSY);v.close()
        v=Volume("failed-but-absent",error=errno.EIO,post=1);v.execute(UNCERTAIN,1,observation=ABSENT);v.close()
        v=Volume("guard-lost-after",lost=1);v.execute(UNCERTAIN,1,observation=ABSENT);v.close()
        print("PASS 17 privileged adapter fixture groups; exactly one normal syscall stub, no real unmount")
if __name__=="__main__":main()

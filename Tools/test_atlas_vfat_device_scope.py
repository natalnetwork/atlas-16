"""Whole block-disk observation with synthetic kernel metadata.
The real implementation reads disposable sysfs-layout directories via
test-only syscall wrappers; no real USB or block device is accessed.
"""
import argparse, ctypes as C, os, subprocess, tempfile
from pathlib import Path
from test_atlas_vfat_release_lifecycle import FIXTURE, READY
from test_atlas_vfat_exchange import P, Result, OK
ROOT=Path(__file__).resolve().parents[1]
PRESENT, ABSENT, BUSY, PROPAGATING, CHANGE, UNAVAILABLE, NOT_PREPARED, SWAP=range(8)
# Extend the existing real-file release fixture. Only the kernel evidence
# paths are redirected. Real directory traversal, attributes, and inode
# identity checks execute unchanged.
EXT=r'''
#include <sys/statfs.h>
#include <linux/magic.h>
#include <stdio.h>
static char fake_sysfs[PATH_MAX],fake_swaps[PATH_MAX];
static int fake_fs_wrong,fake_proc_wrong;
void fixture_set_sysfs(const char *p,const char *swap){
    assert(strlen(p)<sizeof fake_sysfs&&strlen(swap)<sizeof fake_swaps);
    strcpy(fake_sysfs,p);strcpy(fake_swaps,swap);
}
void fixture_sysfs_wrong(int wrong){fake_fs_wrong=wrong;}
void fixture_proc_wrong(int wrong){fake_proc_wrong=wrong;}
int __real_fstatfs(int,struct statfs *);
int __wrap_fstatfs(int fd,struct statfs *s){
    int rc=__real_fstatfs(fd,s);
    char n[64],p[PATH_MAX];snprintf(n,sizeof n,"/proc/self/fd/%d",fd);
    ssize_t len=readlink(n,p,sizeof p-1);
    if(!rc&&len>=0){p[len]=0;
        if(!strncmp(p,fake_sysfs,strlen(fake_sysfs))&&p[strlen(fake_sysfs)]=='/')
            s->f_type=fake_fs_wrong?TMPFS_MAGIC:SYSFS_MAGIC;
        if(!strcmp(p,evidence)||!strcmp(p,fake_swaps))s->f_type=fake_proc_wrong?TMPFS_MAGIC:PROC_SUPER_MAGIC;
    }
    return rc;
}
'''
# Insert redirection into existing fixture open wrapper, declarations first.
FIXTURE=FIXTURE.replace('static char evidence[PATH_MAX];','static char evidence[PATH_MAX];\nstatic char fake_sysfs[PATH_MAX],fake_swaps[PATH_MAX];\n#include <stdio.h>')
FIXTURE=FIXTURE.replace('if(!strcmp(p,"/proc/self/mountinfo"))','''if(!strcmp(p,"/proc/swaps"))return __real_open(fake_swaps,flags);
    if(!strncmp(p,"/sys/dev/block/",15)){
        char path[PATH_MAX];int n=snprintf(path,sizeof path,"%s/dev/block/%s",fake_sysfs,p+15);
        assert(n>0&&n<(int)sizeof path);return __real_open(path,flags);
    }
    if(!strcmp(p,"/proc/self/mountinfo"))''')
EXT=EXT.replace('static char fake_sysfs[PATH_MAX],fake_swaps[PATH_MAX];','')
FIXTURE+=EXT
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_vfat_device_scope.c")
    parser.add_argument("--release-source",type=Path,default=ROOT/"Software/tools/atlas_vfat_release.c")
    a=parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td); h=d/"fixture.c"; h.write_text(FIXTURE); lib=d/"scope.so";tools=ROOT/"Software/tools"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-fPIC","-shared","-I"+str(tools),str(h),str(a.source),str(a.release_source),
            str(tools/"atlas_vfat_exchange.c"),"-Wl,--wrap=open","-Wl,--wrap=fsync","-Wl,--wrap=fstatfs","-o",str(lib)],check=True)
        l=C.CDLL(str(lib))
        sigs={
            "fixture_mount":([C.c_char_p],P),"fixture_set_evidence":([C.c_char_p],None),"fixture_set_sysfs":([C.c_char_p,C.c_char_p],None),
            "fixture_sysfs_wrong":([C.c_int],None),"fixture_proc_wrong":([C.c_int],None),"fixture_change_namespace":([P],None),
            "atlas_vfat_exchange_open":([P,C.POINTER(P)],Result),"atlas_vfat_exchange_prepare_release":([C.POINTER(P),C.POINTER(P),READY,P,C.POINTER(P)],Result),
            "atlas_vfat_release_close":([P],None),"atlas_vfat_mount_close":([P],None),"atlas_vfat_exchange_close":([P],None),
            "atlas_vfat_device_scope_open":([P,C.POINTER(P)],C.c_int),"atlas_vfat_device_scope_check":([P,P],C.c_int),"atlas_vfat_device_scope_close":([P],None)
        }
        for n,(args,restype) in sigs.items():
            fn=getattr(l,n);fn.argtypes=args;fn.restype=restype
        base=b"19 12 0:34 / / rw - overlay overlay rw\n"
        header=b"Filename\t\t\t\tType\t\tSize\t\tUsed\t\tPriority\n"
        class Volume:
            def __init__(self,name,whole=False):
                self.root=d/name; self.root.mkdir(); self.sy=d/(name+"-sys");self.sy.mkdir()
                self.dev=self.sy/"dev"/"block";self.dev.mkdir(parents=True)
                self.disk=self.sy/"devices"/"pci"/"block"/"sdb";self.disk.mkdir(parents=True)
                self.attr(self.disk,"dev","8:17" if whole else "8:16");self.attr(self.disk,"diskseq","555");self.attr(self.disk,"size","4096")
                (self.disk/"holders").mkdir(); (self.disk/"slaves").mkdir();(self.dev/("8:17" if whole else "8:16")).symlink_to(self.disk)
                if whole:self.part=self.disk
                else:
                    self.part=self.addpart("sdb1",17,1,16,1000);self.sibling=self.addpart("sdb2",18,2,1100,1000)
                (self.disk/"queue").mkdir()
                self.swap=d/(name+"-swap");self.swap.write_bytes(header)
                self.evidence=d/(name+"-mountinfo");self.record=b"42 19 8:17 / "+os.fsencode(self.root)+b" rw,nosuid,nodev,noexec - vfat /dev/sdb1 rw\n"
                self.feed(base+self.record);l.fixture_set_sysfs(os.fsencode(self.sy),os.fsencode(self.swap));l.fixture_sysfs_wrong(0);l.fixture_proc_wrong(0)
                self.mount=P(l.fixture_mount(os.fsencode(self.root)));self.exchange=P();self.ticket=P();self.scope=P()
                assert l.atlas_vfat_exchange_open(self.mount,C.byref(self.exchange)).code==OK
                self.ready=READY(lambda _:1)
            @staticmethod
            def attr(p,n,v): (p/n).write_text(v+"\n")
            def addpart(self,name,minor,no,start,size):
                p=self.disk/name;p.mkdir();self.attr(p,"dev",f"8:{minor}");self.attr(p,"partition",str(no));self.attr(p,"start",str(start));self.attr(p,"size",str(size));(p/"holders").mkdir();(self.dev/f"8:{minor}").symlink_to(p);return p
            def feed(self,data): self.evidence.write_bytes(data);l.fixture_set_evidence(os.fsencode(self.evidence))
            def capture(self,expect=PRESENT):
                got=l.atlas_vfat_device_scope_open(self.mount,C.byref(self.scope));assert got==expect,(got,expect)
                assert bool(self.scope)==(expect==PRESENT)
            def prepare(self):
                assert l.atlas_vfat_exchange_prepare_release(C.byref(self.mount),C.byref(self.exchange),self.ready,None,C.byref(self.ticket)).code==OK
                assert not self.mount and not self.exchange and self.ticket
            def check(self,expect):
                got=l.atlas_vfat_device_scope_check(self.scope,self.ticket);assert got==expect,(got,expect)
            def close(self):
                if self.scope:l.atlas_vfat_device_scope_close(self.scope)
                if self.ticket:l.atlas_vfat_release_close(self.ticket)
                if self.exchange:l.atlas_vfat_exchange_close(self.exchange)
                if self.mount:l.atlas_vfat_mount_close(self.mount)
        sibling=b"43 19 8:18 / /sibling rw - ext4 /dev/sdb2 rw\n"
        whole=b"44 19 8:16 / /whole rw - ext4 /dev/sdb rw\n"
        independent=b"45 19 8:19 / /other rw - ext4 /dev/other rw\n"
        v=Volume("happy");v.capture();v.check(NOT_PREPARED);v.prepare();v.check(PRESENT)
        v.feed(base+v.record+independent);v.check(PRESENT)
        v.feed(base+v.record+sibling);v.check(BUSY);v.feed(base+v.record+whole);v.check(BUSY)
        v.feed(base);v.check(ABSENT);v.feed(base+sibling);v.check(BUSY);v.close()
        v=Volume("whole-device",whole=True);v.capture();v.prepare();v.check(PRESENT);v.feed(base);v.check(ABSENT);v.close()
        v=Volume("whole-overlaps-partition",whole=True);v.addpart("sdb2",18,2,1100,1000);v.capture(BUSY);v.close()
        v=Volume("bad-propagation");v.feed(base+v.record.replace(b" - vfat",b" shared:0 - vfat"));v.capture(UNAVAILABLE);v.close()
        v=Volume("unknown-propagation");v.feed(base+v.record.replace(b" - vfat",b" other:3 - vfat"));v.capture(UNAVAILABLE);v.close()
        v=Volume("private");v.feed(base.replace(b" rw -",b" rw shared:7 -")+v.record);v.capture(PROPAGATING);v.close()
        v=Volume("slave");v.feed(base+v.record.replace(b" - vfat",b" master:4 - vfat"));v.capture(PROPAGATING);v.close()
        v=Volume("partition-mounted");v.feed(base+v.record+sibling);v.capture(BUSY);v.close()
        v=Volume("holder");(v.sibling/"holders"/"dm-0").symlink_to(v.disk);v.capture(BUSY);v.close()
        v=Volume("stacked");(v.disk/"slaves"/"loop0").symlink_to(v.part);v.capture(BUSY);v.close()
        v=Volume("swap");v.swap.write_bytes(header+b"/dev/sdb2 partition 100 0 -2\n");v.capture(SWAP);v.close()
        v=Volume("bad-swap");v.swap.write_bytes(b"bad\n");v.capture(UNAVAILABLE);v.close()
        v=Volume("wrong-filesystem");l.fixture_sysfs_wrong(1);v.capture(UNAVAILABLE);v.close()
        v=Volume("wrong-procfs");l.fixture_proc_wrong(1);v.capture(UNAVAILABLE);v.close()
        v=Volume("sibling-link");(v.dev/"8:18").unlink();(v.dev/"8:18").symlink_to(v.part);v.capture(UNAVAILABLE);v.close()
        v=Volume("no-diskseq");(v.disk/"diskseq").unlink();v.capture(UNAVAILABLE);v.close()
        v=Volume("bad-dev");v.attr(v.sibling,"dev","8:17");v.capture(UNAVAILABLE);v.close()
        v=Volume("changed-disk");v.capture();v.prepare();v.attr(v.disk,"diskseq","556");v.check(CHANGE);v.close()
        v=Volume("changed-partition");v.capture();v.prepare();v.attr(v.sibling,"start","1200");v.check(CHANGE);v.close()
        v=Volume("new-partition");v.capture();v.prepare();v.addpart("sdb3",19,3,3000,500);v.check(CHANGE);v.close()
        v=Volume("lost-identity");v.capture();v.prepare();(v.dev/"8:17").unlink();v.check(CHANGE);v.close()
        v=Volume("late-share");v.capture();v.prepare();v.feed(base.replace(b" rw -",b" rw shared:7 -")+v.record);v.check(PROPAGATING);v.close()
        v=Volume("late-swap");v.capture();v.prepare();v.swap.write_bytes(header+b"/swapfile file 100 0 -2\n");v.check(SWAP);v.close()
        v=Volume("late-holder");v.capture();v.prepare();(v.disk/"holders"/"dm-0").symlink_to(v.sibling);v.check(BUSY);v.close()
        v=Volume("foreign-admission");v.capture()
        other=P(l.fixture_mount(os.fsencode(v.root)));other_exchange=P();other_ticket=P()
        assert l.atlas_vfat_exchange_open(other,C.byref(other_exchange)).code==OK
        assert l.atlas_vfat_exchange_prepare_release(C.byref(other),C.byref(other_exchange),v.ready,None,C.byref(other_ticket)).code==OK
        assert l.atlas_vfat_device_scope_check(v.scope,other_ticket)==CHANGE
        l.atlas_vfat_release_close(other_ticket);v.close()
        v=Volume("ns-change");v.capture();v.prepare();l.fixture_change_namespace(v.ticket);v.check(CHANGE);v.close()
        print("PASS 26 whole-device scope groups, live file/dir traversal, positive/negative synthetic kernel evidence; no physical eject")
if __name__=="__main__":main()

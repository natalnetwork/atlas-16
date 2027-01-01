#!/usr/bin/env python3
"""Read-only unmounted whole-disk scope; synthetic sysfs and mountinfo.
No real block device opens, mounts, swap, or namespace changes."""
import argparse
import ctypes as C
import os
from pathlib import Path
import subprocess
import struct
import tempfile
from test_atlas_vfat_device_scope import FIXTURE

ROOT=Path(__file__).resolve().parents[1]
P=C.c_void_p
PRESENT,ABSENT,BUSY,PROPAGATING,CHANGED,UNAVAILABLE,NOT_PREPARED,SWAP=range(8)
AVR_ABSENT,AVR_UNAVAILABLE,AVR_INVALID,AVR_BUSY,AVR_PROPAGATING=1,5,8,9,10
class Id(C.Structure):
    _fields_=[('major',C.c_uint32),('minor',C.c_uint32)]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--release-source',type=Path,default=ROOT/'Software/tools/atlas_vfat_release.c')
    p.add_argument('--scope-source',type=Path,default=ROOT/'Software/tools/atlas_vfat_device_scope.c')
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);fixture=d/'fixture.c';fixture.write_text(FIXTURE);lib=d/'scope.so';t=ROOT/'Software/tools'
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(t),str(fixture),str(a.scope_source),str(a.release_source),str(t/'atlas_vfat_exchange.c'),'-Wl,--wrap=open','-Wl,--wrap=fsync','-Wl,--wrap=fstatfs','-o',str(lib)],check=True)
        l=C.CDLL(str(lib))
        sigs={
            'atlas_vfat_unmounted_mountinfo_check':([C.c_char_p,C.c_size_t,C.POINTER(Id),C.c_size_t],C.c_int),
            'atlas_vfat_unmounted_scope_open':([C.c_uint32,C.c_uint32,C.c_uint64,C.c_uint64,C.POINTER(P)],C.c_int),
            'atlas_vfat_unmounted_scope_check':([P],C.c_int),
            'atlas_vfat_unmounted_scope_close':([P],None),
            'atlas_vfat_attached_ro_mountinfo_check':([C.c_char_p,C.c_size_t,C.c_char_p,C.c_uint64,C.c_uint32,C.c_uint32,C.POINTER(Id),C.c_size_t],C.c_int),
            'atlas_vfat_unmounted_scope_observe_attached_ro':([P,C.c_char_p,C.c_uint64],C.c_int),
            'atlas_vfat_unmounted_scope_observe_attached_rw':([P,C.c_char_p,C.c_uint64],C.c_int),
            'atlas_vfat_unmounted_scope_observe_unmounted':([P],C.c_int),
            'atlas_vfat_unmounted_scope_live_wire':([P,P,C.c_int,P,C.POINTER(C.c_size_t)],C.c_int),
            'atlas_vfat_device_scope_open':([P,C.POINTER(P)],C.c_int),
            'atlas_vfat_device_scope_live_wire':([P,P,C.c_int,P,C.POINTER(C.c_size_t)],C.c_int),
            'atlas_vfat_device_scope_close':([P],None),
            'fixture_mount':([C.c_char_p],P),
            'atlas_vfat_mount_close':([P],None),
            'fixture_set_sysfs':([C.c_char_p,C.c_char_p],None),
            'fixture_set_evidence':([C.c_char_p],None),
            'fixture_sysfs_wrong':([C.c_int],None),
            'fixture_proc_wrong':([C.c_int],None)}
        for name,(args,result) in sigs.items():
            fn=getattr(l,name);fn.argtypes=args;fn.restype=result
        baseline=b'19 12 0:34 / / rw - overlay overlay rw\n'
        part=b'42 19 8:17 / /media/ATLAS rw,nosuid,nodev,noexec - vfat /dev/sdb1 rw\n'
        ids=(Id*3)(Id(8,16),Id(8,17),Id(8,18));cases=0
        def check(raw,want,members=ids,n=3):
            nonlocal cases
            cases+=1;got=l.atlas_vfat_unmounted_mountinfo_check(raw,len(raw),members,n)
            assert got==want,(got,want,raw[:200])
        check(baseline,AVR_ABSENT)
        for minor in (16,17,18):
            row=part.replace(b'8:17',f'8:{minor}'.encode())
            check(baseline+row,AVR_BUSY)
            check(baseline+row.replace(b' vfat ',b' ext4 '),AVR_BUSY)
        check(baseline+part.replace(b'8:17',b'8:19'),AVR_ABSENT)
        for tag in (b'shared:12',b'master:8',b'propagate_from:42'):
            check(baseline.replace(b' - ',b' '+tag+b' - '),AVR_PROPAGATING)
        check(baseline.replace(b' - ',b' unbindable - '),AVR_ABSENT)
        for raw in (baseline+baseline,baseline+part[:-1],baseline+b'broken\n',baseline.replace(b'0:34',b'0:x'),baseline.replace(b' - ',b' strange - '),part,b'',baseline+b'\x00'):
            check(raw,AVR_UNAVAILABLE)
        check(baseline,AVR_INVALID,None,0)
        check(baseline,AVR_INVALID,(Id*2)(Id(8,17),Id(8,17)),2)
        check(baseline,AVR_INVALID,(Id*1)(Id(0,0)),1)
        # Actual traversal of synthetic sysfs and complete mount/sysfs evidence.
        sy=d/'sys';dev=sy/'dev/block';dev.mkdir(parents=True)
        disk=sy/'devices/pci/block/sdb';disk.mkdir(parents=True)
        def attr(p,n,v):(p/n).write_text(str(v)+'\n')
        attr(disk,'dev','8:16');attr(disk,'diskseq',555);attr(disk,'size',4096)
        (disk/'holders').mkdir();(disk/'slaves').mkdir();(dev/'8:16').symlink_to(disk)
        for name,num,offset in (('sdb1',17,16),('sdb2',18,1100)):
            pth=disk/name;pth.mkdir();attr(pth,'dev',f'8:{num}');attr(pth,'partition',num-16);attr(pth,'start',offset);attr(pth,'size',1000);(pth/'holders').mkdir();(dev/f'8:{num}').symlink_to(pth)
        sw=d/'swaps';sw.write_text('Filename\tType\tSize\tUsed\tPriority\n')
        evidence=d/'mounts';evidence.write_bytes(baseline)
        l.fixture_set_sysfs(os.fsencode(sy),os.fsencode(sw));l.fixture_set_evidence(os.fsencode(evidence))
        def op(want,seq=555,size=512000,minor=17):
            nonlocal cases
            cases+=1;q=P(123)
            got=l.atlas_vfat_unmounted_scope_open(8,minor,seq,size,C.byref(q))
            assert got==want and bool(q)==(want==ABSENT),(got,want,q)
            return q
        def chk(q,want):
            nonlocal cases
            cases+=1;got=l.atlas_vfat_unmounted_scope_check(q);assert got==want,(got,want)
        q=op(ABSENT);chk(q,ABSENT);evidence.write_bytes(baseline+part);chk(q,BUSY)
        evidence.write_bytes(baseline);chk(q,BUSY);l.atlas_vfat_unmounted_scope_close(q) # sticky
        q=op(ABSENT);attr(disk,'diskseq',556);chk(q,CHANGED);l.atlas_vfat_unmounted_scope_close(q);attr(disk,'diskseq',555)
        q=op(ABSENT);attr(disk/'sdb1','size',1001);chk(q,CHANGED);l.atlas_vfat_unmounted_scope_close(q);attr(disk/'sdb1','size',1000)
        q=op(ABSENT);(disk/'sdb2'/'holders'/'consumer').touch();chk(q,BUSY);l.atlas_vfat_unmounted_scope_close(q);(disk/'sdb2'/'holders'/'consumer').unlink()
        op(CHANGED,seq=554);op(CHANGED,size=511488);op(CHANGED,minor=99)
        op(BUSY,minor=16,size=4096*512) # whole disk has partitions
        evidence.write_bytes(baseline+part.replace(b'8:17',b'8:18'));op(BUSY)
        evidence.write_bytes(baseline.replace(b' - ',b' shared:1 - '));op(PROPAGATING)
        evidence.write_bytes(baseline+b'broken\n');op(UNAVAILABLE)
        evidence.write_bytes(baseline);sw.write_text('Filename\tType\tSize\tUsed\tPriority\n/swap file 1 1 1\n');op(SWAP)
        sw.write_text('Filename\tType\tSize\tUsed\tPriority\n');l.fixture_sysfs_wrong(1);op(UNAVAILABLE);l.fixture_sysfs_wrong(0)
        l.fixture_proc_wrong(1);op(UNAVAILABLE);l.fixture_proc_wrong(0)
        ro=part.replace(b'rw,nosuid',b'ro,nosuid')
        def check_ro(blob,want):
            nonlocal cases
            cases+=1;got=l.atlas_vfat_attached_ro_mountinfo_check(blob,len(blob),b'/media/ATLAS',42,8,17,ids,3)
            assert got==want,(got,want,blob[:250])
        check_ro(baseline+ro,0)
        check_ro(baseline+part,4)
        check_ro(baseline+ro.replace(b'/dev/sdb1 rw',b'/dev/sdb1 ro'),4)
        check_ro(baseline+ro.replace(b'nodev',b'dev'),4)
        check_ro(baseline+ro.replace(b'8:17',b'8:18'),4)
        check_ro(baseline+ro.replace(b'/media/ATLAS',b'/media/OTHER'),4)
        check_ro(baseline+ro+part.replace(b'42 ',b'43 ').replace(b'/media/ATLAS',b'/other'),2)
        check_ro(baseline+ro+part.replace(b'42 ',b'43 ').replace(b'8:17',b'8:18').replace(b'/media/ATLAS',b'/other'),9)
        check_ro(baseline+ro.replace(b' - ',b' shared:2 - '),10)
        check_ro(baseline,1)
        check_ro(baseline+ro[:-1],5)
        def attached(want,path=b'/media/ATLAS',mid=42,change=None):
            nonlocal cases
            evidence.write_bytes(baseline);v=op(ABSENT)
            evidence.write_bytes(baseline+ro if change is None else change)
            cases+=1;got=l.atlas_vfat_unmounted_scope_observe_attached_ro(v,path,mid);assert got==want,(got,want)
            if want==PRESENT:
                cases+=1;assert l.atlas_vfat_unmounted_scope_observe_attached_ro(v,path,mid)==PRESENT
                cases+=1;assert l.atlas_vfat_unmounted_scope_observe_attached_ro(v,path,mid+1)==CHANGED
            evidence.write_bytes(baseline+ro)
            cases+=1;assert l.atlas_vfat_unmounted_scope_observe_attached_ro(v,path,mid)==(CHANGED if want==PRESENT else want)
            l.atlas_vfat_unmounted_scope_close(v)
        attached(PRESENT)
        attached(CHANGED,change=baseline+part)
        attached(BUSY,change=baseline+ro+part.replace(b'42 ',b'43 ').replace(b'8:17',b'8:18').replace(b'/media/ATLAS',b'/other'))
        attached(PROPAGATING,change=baseline+ro.replace(b' - ',b' shared:2 - '))
        def rw_scope():
            nonlocal cases
            evidence.write_bytes(baseline);v=op(ABSENT);evidence.write_bytes(baseline+ro)
            cases+=1;assert l.atlas_vfat_unmounted_scope_observe_attached_ro(v,b'/media/ATLAS',42)==PRESENT
            evidence.write_bytes(baseline+part);return v
        def rw_check(v,want,path=b'/media/ATLAS',mid=42):
            nonlocal cases
            cases+=1;got=l.atlas_vfat_unmounted_scope_observe_attached_rw(v,path,mid);assert got==want,(got,want)
        evidence.write_bytes(baseline);v=op(ABSENT);evidence.write_bytes(baseline+part)
        rw_check(v,CHANGED);evidence.write_bytes(baseline+ro)
        cases+=1;assert l.atlas_vfat_unmounted_scope_observe_attached_ro(v,b'/media/ATLAS',42)==CHANGED
        l.atlas_vfat_unmounted_scope_close(v)
        v=rw_scope();rw_check(v,PRESENT);rw_check(v,PRESENT);evidence.write_bytes(baseline+ro)
        cases+=1;assert l.atlas_vfat_unmounted_scope_observe_attached_ro(v,b'/media/ATLAS',42)==CHANGED
        evidence.write_bytes(baseline+part);rw_check(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        for blob,want in [(baseline+ro,CHANGED),(baseline,CHANGED),
                          (baseline+part.replace(b'nodev',b'dev'),CHANGED),
                          (baseline+part.replace(b'/dev/sdb1 rw',b'/dev/sdb1 ro'),CHANGED),
                          (baseline+part.replace(b' - ',b' shared:2 - '),PROPAGATING),
                          (baseline+part+part.replace(b'42 ',b'43 ').replace(b'/media/ATLAS',b'/other'),BUSY),
                          (baseline+part+part.replace(b'42 ',b'43 ').replace(b'8:17',b'8:18').replace(b'/media/ATLAS',b'/other'),BUSY)]:
            v=rw_scope();evidence.write_bytes(blob);rw_check(v,want)
            evidence.write_bytes(baseline+part);rw_check(v,want);l.atlas_vfat_unmounted_scope_close(v)
        v=rw_scope();rw_check(v,CHANGED,path=b'/media/OTHER');rw_check(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        v=rw_scope();rw_check(v,CHANGED,mid=43);rw_check(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        v=rw_scope();attr(disk,'diskseq',556);rw_check(v,CHANGED);attr(disk,'diskseq',555);rw_check(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        v=rw_scope();attr(disk/'sdb2','size',1001);rw_check(v,CHANGED);attr(disk/'sdb2','size',1000);rw_check(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        v=rw_scope();sw.write_text('Filename\tType\tSize\tUsed\tPriority\n/swap file 1 1 1\n');rw_check(v,SWAP)
        sw.write_text('Filename\tType\tSize\tUsed\tPriority\n');rw_check(v,SWAP);l.atlas_vfat_unmounted_scope_close(v)
        def gone(v,want):
            nonlocal cases
            cases+=1;got=l.atlas_vfat_unmounted_scope_observe_unmounted(v);assert got==want,(got,want)
        evidence.write_bytes(baseline);v=op(ABSENT);gone(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        for rw in (False,True):
            v=rw_scope()
            if rw:rw_check(v,PRESENT)
            else:evidence.write_bytes(baseline+ro)
            evidence.write_bytes(baseline);gone(v,ABSENT);gone(v,ABSENT)
            evidence.write_bytes(baseline+ro);cases+=1;assert l.atlas_vfat_unmounted_scope_observe_attached_ro(v,b'/media/ATLAS',42)==CHANGED
            l.atlas_vfat_unmounted_scope_close(v)
        v=rw_scope();gone(v,BUSY);evidence.write_bytes(baseline);gone(v,BUSY);l.atlas_vfat_unmounted_scope_close(v)
        v=rw_scope();evidence.write_bytes(baseline+part.replace(b'8:17',b'8:18'));gone(v,BUSY);evidence.write_bytes(baseline);gone(v,BUSY);l.atlas_vfat_unmounted_scope_close(v)
        v=rw_scope();evidence.write_bytes(baseline);attr(disk,'diskseq',556);gone(v,CHANGED);attr(disk,'diskseq',555);gone(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        v=rw_scope();evidence.write_bytes(baseline.replace(b' - ',b' shared:1 - '));gone(v,PROPAGATING);evidence.write_bytes(baseline);gone(v,PROPAGATING);l.atlas_vfat_unmounted_scope_close(v)
        # Canonical receipt bytes must come from the original pre-mount
        # inventory, not from a newly captured disk after enable.
        root=d/'fixture-root';root.mkdir();path=os.fsencode(root)
        wr=part.replace(b'/media/ATLAS',path);rr=ro.replace(b'/media/ATLAS',path)
        fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);foreign=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
        m=P(l.fixture_mount(path));assert m
        def wire(v,want,source=fd,old=False):
            nonlocal cases
            cases+=1;n=C.c_size_t(999);buf=(C.c_uint8*(20+256*48))(*([0xa5]*(20+256*48)))
            fn=l.atlas_vfat_device_scope_live_wire if old else l.atlas_vfat_unmounted_scope_live_wire
            rc=fn(v,m,source,buf,C.byref(n));assert rc==want,(rc,want)
            if want!=PRESENT:assert n.value==0 and not any(buf);return b''
            assert n.value==20+3*48 and bytes(buf)[n.value:]==bytes(len(buf)-n.value)
            return bytes(buf)[:n.value]
        def ow(stage=2):
            nonlocal cases
            evidence.write_bytes(baseline);v=op(ABSENT)
            if stage>=1:
                evidence.write_bytes(baseline+rr);cases+=1;assert l.atlas_vfat_unmounted_scope_observe_attached_ro(v,path,42)==PRESENT
            if stage>=2:
                evidence.write_bytes(baseline+wr);cases+=1;assert l.atlas_vfat_unmounted_scope_observe_attached_rw(v,path,42)==PRESENT
            return v
        v=ow(0);wire(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        v=ow(1);wire(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        v=ow();a=wire(v,PRESENT);assert struct.unpack_from('<QIII',a)==(555,3,8,17)
        fresh=P();assert l.atlas_vfat_device_scope_open(m,C.byref(fresh))==PRESENT
        assert wire(fresh,PRESENT,old=True)==a;assert wire(v,PRESENT)==a;l.atlas_vfat_device_scope_close(fresh);l.atlas_vfat_unmounted_scope_close(v)
        v=ow();wire(v,CHANGED,source=foreign);wire(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        v=ow();attr(disk,'diskseq',556);wire(v,CHANGED);attr(disk,'diskseq',555);wire(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        v=ow();evidence.write_bytes(baseline+wr+wr.replace(b'42 ',b'43 ').replace(path,b'/alias'));wire(v,BUSY);evidence.write_bytes(baseline+wr);wire(v,BUSY);l.atlas_vfat_unmounted_scope_close(v)
        v=ow();evidence.write_bytes(baseline);gone(v,ABSENT);wire(v,CHANGED);l.atlas_vfat_unmounted_scope_close(v)
        os.close(fd);os.close(foreign);l.atlas_vfat_mount_close(m)
        print(f'PASS {cases} independent unmounted and transitional scope cases; no block-device access')
if __name__=='__main__':main()

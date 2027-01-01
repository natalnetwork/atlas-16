#!/usr/bin/env python3
"""Real ordinary-directory identity pin guard and refusal of absent private scope."""
import ctypes as C,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);base=ROOT/'Software/tools';lib=d/'scope.so'
    sources=[base/n for n in ('atlas_file_mount_witness.c','atlas_vfat_intent.c','atlas_vfat_retained_status.c','atlas_vfat_mount.c','atlas_vfat_exchange.c','atlas_vfat_release.c')]
    extra=base/'atlas_internal_journal_scope.c'
    if extra.exists():sources.append(extra)
    subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC',*map(str,sources),'-lcrypto','-o',str(lib)],check=True)
    l=C.CDLL(str(lib));P=C.c_void_p
    pin=getattr(l,'atlas_mount_witness_guard_scope',None);op=getattr(l,'atlas_internal_journal_scope_open',None)
    assert pin and op,'missing internal live scope identity/admission'
    pin.argtypes=[P,C.c_int,C.c_uint64,C.c_uint32,C.c_uint32];pin.restype=C.c_int
    op.argtypes=[C.c_uint64,C.c_uint32,C.c_uint32,C.POINTER(P)];op.restype=C.c_int
    wopen=l.atlas_mount_witness_open;wopen.argtypes=[C.c_char_p,C.POINTER(P)];wopen.restype=C.c_int
    close=l.atlas_mount_witness_close;close.argtypes=[P]
    p=d/'root';p.mkdir(mode=0o700);fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    s=os.fstat(fd);ident=int(next(x.split(':')[1] for x in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines() if x.startswith('mnt_id:')))
    def witness():
        w=P();assert wopen(os.fsencode(p),C.byref(w))==0;return w
    w=witness();assert pin(w,fd,ident,os.major(s.st_dev),os.minor(s.st_dev))==0
    assert pin(w,fd,ident+1,os.major(s.st_dev),os.minor(s.st_dev))!=0
    assert pin(w,fd,ident,os.major(s.st_dev),os.minor(s.st_dev))!=0;close(w)
    w=witness();assert pin(w,fd,ident,os.major(s.st_dev),os.minor(s.st_dev)+1)!=0
    assert pin(w,fd,ident,os.major(s.st_dev),os.minor(s.st_dev))!=0;close(w)
    os.close(fd)
    for id,maj,minor in ((0,179,3),(42,0,3),(42,179,3)):
        scope=P(123);assert op(id,maj,minor,C.byref(scope))!=0 and not scope
    print('PASS actual mount ID/device identity pin and sticky loss; invalid live journal scope refused')
if __name__=='__main__':main()

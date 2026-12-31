"""Exact-FD internal journal protection, disposable Linux directories."""
import ctypes as C,os,tempfile
from pathlib import Path
from test_atlas_file_journal import ROOT,build,load,HOOK,State,OK,IO,FENCE,CORRUPT,NEW,PENDING,CLEAR,MARKER,decode,fake
from test_atlas_file_rpc import Ingress,rcp,md
GUARD=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_int)
def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=d/"j.so";p=ROOT/"Software/tools"
        build(lib,source=os.environ.get("ATLAS_JOURNAL_SOURCE"),flags=(str(p/"atlas_file_mount_witness.c"),));l=load(lib);ptr=C.c_void_p
        l.atlas_mount_witness_open.argtypes=[C.c_char_p,C.POINTER(ptr)];l.atlas_mount_witness_open.restype=C.c_int
        l.atlas_mount_witness_dup_fd.argtypes=[ptr];l.atlas_mount_witness_dup_fd.restype=C.c_int
        l.atlas_mount_witness_close.argtypes=[ptr];l.atlas_mount_witness_close.restype=None
        l.atlas_journal_open_guarded.argtypes=[C.c_int,C.c_int,HOOK,ptr,GUARD,ptr,C.POINTER(ptr)]
        l.atlas_journal_open_guarded.restype=C.c_int
        g=GUARD(("atlas_mount_witness_guard",l))
        for case,step in [("normal",0),("before-replace",4),("after-replace",6)]:
            root=d/case;root.mkdir(mode=0o700);old=d/(case+"-detached")
            w=ptr();assert l.atlas_mount_witness_open(os.fsencode(root),C.byref(w))==0
            hit=[]
            def hook(_,op,checkpoint):
                if op==2 and checkpoint==step:
                    root.rename(old);root.mkdir(mode=0o700);(root/"sentinel").write_bytes(b"untouched");hit.append(1)
                return 0
            h=HOOK(hook);fd=l.atlas_mount_witness_dup_fd(w);j=ptr()
            assert fd>=0 and l.atlas_journal_open_guarded(fd,NEW,h,None,g,w,C.byref(j))==OK
            os.close(fd)
            try:
                serial=C.c_uint64(999)
                r=l.atlas_journal_begin(j,C.byref(Ingress(1,1,7)),C.byref(rcp(fake())),b"NEW.TXT",0,1,md(b"x"),C.byref(serial))
                s=State()
                if not step:assert r==OK and serial.value==1 and l.atlas_journal_state(j,C.byref(s))==OK and s.phase==PENDING
                else:
                    assert hit and r in (IO,FENCE) and serial.value==0 and l.atlas_journal_state(j,C.byref(s))==FENCE
                    assert list(root.iterdir())==[root/"sentinel"] and (root/"sentinel").read_bytes()==b"untouched"
                    assert decode((old/MARKER).read_bytes())["phase"]==(CLEAR if step==4 else PENDING)
                    (root/"sentinel").unlink();root.rmdir();old.rename(root)
                    assert l.atlas_journal_state(j,C.byref(s))==FENCE
                print("PASS guarded journal",case,flush=True)
            finally:l.atlas_journal_close(j);l.atlas_mount_witness_close(w)
        root=d/"expected";wrong=d/"wrong";root.mkdir(mode=0o700);wrong.mkdir(mode=0o700)
        w=ptr();assert l.atlas_mount_witness_open(os.fsencode(root),C.byref(w))==0
        fd=os.open(wrong,os.O_RDONLY|os.O_DIRECTORY);j=ptr()
        try:
            assert l.atlas_journal_open_guarded(fd,NEW,HOOK(),None,g,w,C.byref(j))==CORRUPT
            assert not j and not list(wrong.iterdir()) and not list(root.iterdir())
        finally:os.close(fd);l.atlas_mount_witness_close(w)
        print("PASS guarded journal wrong descriptor rejected")
if __name__=="__main__":main()

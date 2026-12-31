"""Paired host-only guarded/unguarded regular-image COMMIT timing.
No HPS cycles, no media throughput or physical durability estimate.
"""
import ctypes as C,json,os,tempfile,time
from pathlib import Path
from test_atlas_file_store import build,load,Store,Client,HOOK
from test_atlas_file_journal import J,NEW,OK
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,COMMIT
from test_atlas_file_durable import Backend
from test_atlas_file_mount_store import GUARD
def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=d/"s.so"
        build(lib,flags=(str(ROOT/"Software/tools/atlas_file_mount_witness.c"),))
        l=load(lib);ptr=C.c_void_p
        l.atlas_mount_witness_open.argtypes=[C.c_char_p,C.POINTER(ptr)];l.atlas_mount_witness_open.restype=C.c_int
        l.atlas_mount_witness_dup_fd.argtypes=[ptr];l.atlas_mount_witness_dup_fd.restype=C.c_int
        l.atlas_mount_witness_close.argtypes=[ptr];l.atlas_mount_witness_close.restype=None
        l.atlas_store_open_guarded.argtypes=[C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,C.c_void_p,GUARD,ptr,C.POINTER(ptr)]
        l.atlas_store_open_guarded.restype=C.c_uint16
        data=bytes(range(256))*16384
        result={}
        for guarded in (False,True):
            root=d/("guarded" if guarded else "baseline");root.mkdir()
            jr=root/"j";jr.mkdir(mode=0o700)
            path=root/"store";s=GenerationStore.initialize(path,build_image({"A.TXT":b"original"}))
            original=s.read();witness=ptr()
            if guarded:
                assert l.atlas_mount_witness_open(os.fsencode(path),C.byref(witness))==0
                fd=l.atlas_mount_witness_dup_fd(witness)
                b=Store.__new__(Store);b.l=l;b.s=ptr();b.cb=HOOK();b.guard=GUARD(("atlas_mount_witness_guard",l));b.backend=Backend()
                try:b.code=l.atlas_store_open_guarded(fd,3,None,0,None,0,b.cb,None,b.guard,witness,C.byref(b.s))
                finally:os.close(fd)
                assert b.code==0 and l.atlas_store_backend(b.s,C.byref(b.backend))==0
            else:b=Store(l,path)
            try:
                with b,J(l,jr,NEW) as j,Client(l,j,b) as a:
                    assert a.bind(original.receipt)=="OK"
                    t=a.fill("BIG.BIN",data);start=time.monotonic_ns()
                    q=a.call(COMMIT,txid=t);elapsed=(time.monotonic_ns()-start)/1e9
                    assert q["outcome"]=="COMMITTED",q
                    found=s.read()
                    from atlasfs import update_copy
                    assert found.image==update_copy(original.image,{"BIG.BIN":data})
                    assert a.finish()==OK
                    result["guarded" if guarded else "baseline"]={"commit_seconds":round(elapsed,4),"bytes":len(data)}
            finally:
                if witness:l.atlas_mount_witness_close(witness)
        print(json.dumps({"scope":"single paired x86/Linux host sample only, not HPS benchmark",**result},indent=2))
if __name__=="__main__":main()

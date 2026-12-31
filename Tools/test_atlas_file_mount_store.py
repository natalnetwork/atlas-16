"""Live mount witness + actual C durable store on disposable regular images."""
import ctypes as C,os,tempfile
from pathlib import Path
from test_atlas_file_store import build,load,Store,Client,HOOK
from test_atlas_file_journal import J,NEW,OK,PENDING
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,PHASE,COMMIT,CODE
GUARD=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_int)

def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=d/"s.so"
        build(lib,source=os.environ.get("ATLAS_STORE_SOURCE"),flags=(str(ROOT/"Software/tools/atlas_file_mount_witness.c"),))
        l=load(lib);ptr=C.c_void_p
        l.atlas_mount_witness_open.argtypes=[C.c_char_p,C.POINTER(ptr)];l.atlas_mount_witness_open.restype=C.c_int
        l.atlas_mount_witness_dup_fd.argtypes=[ptr];l.atlas_mount_witness_dup_fd.restype=C.c_int
        l.atlas_mount_witness_close.argtypes=[ptr];l.atlas_mount_witness_close.restype=None
        l.atlas_mount_witness_guard.argtypes=[ptr,C.c_int];l.atlas_mount_witness_guard.restype=C.c_int
        l.atlas_store_open_guarded.argtypes=[C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,C.c_void_p,GUARD,ptr,C.POINTER(ptr)]
        l.atlas_store_open_guarded.restype=C.c_uint16
        from test_atlas_file_durable import Backend
        for case in ("normal","before-commit","pointer-commit","pointer-replaced","batched-write"):
            p=d/case;p.mkdir();jr=p/"journal";jr.mkdir(mode=0o700);root=p/"store";oldpath=p/"detached"
            store=GenerationStore.initialize(root,build_image({"A.TXT":b"original"}));original=store.read()
            witness=ptr();assert l.atlas_mount_witness_open(os.fsencode(root),C.byref(witness))==0
            hit=[]
            def hook(_,kind,phase,lba,attempt):
                if case not in ("normal","batched-write") and not hit and kind==0 and phase==PHASE[case]:
                    hit.append(1);root.rename(oldpath);root.mkdir(mode=0o700);(root/"sentinel").write_bytes(b"untouched")
                return 0
            b=Store.__new__(Store);b.l=l;b.s=ptr();b.cb=HOOK() if case=="batched-write" else HOOK(hook);b.guard=GUARD(("atlas_mount_witness_guard",l));b.backend=Backend()
            if case=="batched-write":
                original_guard=b.guard;counter=[0]
                def guarded_callback(ctx,root_fd):
                    counter[0]+=1
                    if counter[0]==30:
                        hit.append(1);root.rename(oldpath);root.mkdir(mode=0o700);(root/"sentinel").write_bytes(b"untouched")
                    return original_guard(ctx,root_fd)
                b.guard=GUARD(guarded_callback)
            fd=l.atlas_mount_witness_dup_fd(witness);assert fd>=0
            try:
                b.code=l.atlas_store_open_guarded(fd,3,None,0,None,0,b.cb,None,b.guard,witness,C.byref(b.s));assert b.code==0
            finally:os.close(fd)
            assert l.atlas_store_backend(b.s,C.byref(b.backend))==0
            try:
                with J(l,jr,NEW) as j,b,Client(l,j,b) as a:
                    assert a.bind(original.receipt)=="OK"
                    t=a.fill("B.TXT",b"x"*1048576 if case=="batched-write" else b"new file")
                    q=a.call(COMMIT,txid=t)
                    if case=="normal":
                        assert q["outcome"]=="COMMITTED",q
                        assert store.read().receipt.generation==original.receipt.generation+1
                        assert a.finish()==OK
                    else:
                        assert hit and q["code"]=="ACCESS",q
                        assert q["outcome"]=="UNKNOWN" and q["errno"]!=0,q
                        assert list(root.iterdir())==[root/"sentinel"] and (root/"sentinel").read_bytes()==b"untouched"
                        observed=GenerationStore(oldpath).read()
                        assert (observed.receipt==original.receipt)==(case in ("before-commit","pointer-commit","batched-write"))
                        if case=="batched-write":assert q["phase"]==PHASE["image-write"],q
                        assert j.snapshot()["phase"]==PENDING
                        assert a.call(COMMIT,txid=t)==q,"no replay of ambiguous operation"
                        assert l.atlas_mount_witness_guard(witness,-1)!=0
                        # A revoked witness cannot duplicate the pinned root.
                        assert l.atlas_mount_witness_dup_fd(witness)==-1
                    print("PASS guarded store",case,q["code"],q["outcome"],flush=True)
            finally:
                b.close();l.atlas_mount_witness_close(witness)
        root=d/"expected";wrong=d/"wrong"
        GenerationStore.initialize(root,build_image({"A.TXT":b"original"}))
        GenerationStore.initialize(wrong,build_image({"A.TXT":b"other"}))
        witness=ptr();assert l.atlas_mount_witness_open(os.fsencode(root),C.byref(witness))==0
        fd=os.open(wrong,os.O_RDONLY|os.O_DIRECTORY);out=ptr()
        guard=GUARD(("atlas_mount_witness_guard",l))
        try:
            assert l.atlas_store_open_guarded(fd,3,None,0,None,0,HOOK(),None,guard,witness,C.byref(out))==CODE["ACCESS"]
            assert not out and l.atlas_mount_witness_dup_fd(witness)==-1
        finally:
            os.close(fd);l.atlas_mount_witness_close(witness)
        print("PASS wrong root descriptor rejected before store admission")
if __name__=="__main__":main()

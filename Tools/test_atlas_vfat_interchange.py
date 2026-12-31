"""Actual guarded AtlasFS generation read + external exchange composition.
Import staging then exercises the existing C durable RPC as a trusted
fixture. No new guest authority, physical FAT32 mount, MMIO or raw device.
"""
import argparse
import ctypes as C
import errno
import hashlib
import os
from pathlib import Path
import tempfile
from test_atlas_file_store import build,load,Store,Client,HOOK
from test_atlas_file_durable import Backend
from test_atlas_file_journal import J,NEW,OK as AJ_OK,RESOLVED
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,parse_image,rcp,pyr,Rcp,Result,OUT,CODE,COMMIT
from test_atlas_vfat_exchange import P,GUARD,MAX,Result as XResult,OK,LOST,EXISTS,RECOVERY,NOT_FOUND
VERIFY=12
class Export(C.Structure):
    _fields_=[("phase",C.c_int),("source",Result),("destination",XResult),("length",C.c_uint32),("digest",C.c_uint8*32)]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store-source",type=Path)
    parser.add_argument("--interchange-source",type=Path)
    a=parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=d/"i.so";p=ROOT/"Software/tools"
        build(lib,source=a.store_source,flags=(*[str(p/n) for n in ("atlas_file_mount_witness.c","atlas_vfat_mount.c","atlas_vfat_exchange.c")],str(a.interchange_source or p/"atlas_vfat_interchange.c")))
        l=load(lib)
        sigs={
            "atlas_mount_witness_open":([C.c_char_p,C.POINTER(P)],C.c_int),
            "atlas_mount_witness_dup_fd":([P],C.c_int),
            "atlas_mount_witness_close":([P],None),
            "atlas_store_open_guarded":([C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,P,GUARD,P,C.POINTER(P)],C.c_uint16),
            "atlas_store_read_file":([P,C.POINTER(Rcp),C.c_char_p,P,C.c_size_t,C.POINTER(C.c_size_t),C.POINTER(Result)],C.c_uint16),
            "atlas_vfat_exchange_open_guarded":([C.c_int,GUARD,P,C.POINTER(P)],XResult),
            "atlas_vfat_exchange_close":([P],None),
            "atlas_vfat_interchange_export":([P,C.POINTER(Rcp),C.c_char_p,P,C.c_char_p,C.POINTER(Export)],C.c_int),
            "atlas_vfat_interchange_export_replace":([P,C.POINTER(Rcp),C.c_char_p,P,C.c_char_p,P,C.c_size_t,C.POINTER(Export)],C.c_int),
            "atlas_vfat_interchange_prepare_import":([P,C.c_char_p,P,P,C.c_size_t,C.POINTER(C.c_size_t),P],XResult)
        }
        for f,(args,restype) in sigs.items():
            fn=getattr(l,f);fn.argtypes=args;fn.restype=restype
        guard=GUARD(("atlas_mount_witness_guard",l))
        cases=0
        class Pair:
            def __init__(self,name,blocked=()):
                root=d/name;root.mkdir();self.internal=root/"store";self.journal=root/"journal";self.journal.mkdir(mode=0o700)
                self.big=bytes(range(256))*16384
                self.image=GenerationStore.initialize(self.internal,build_image({"A.TXT":b"original","BIG.BIN":self.big,"EMPTY.BIN":b""}))
                self.original=self.image.read();self.ext=root/"external";self.ext.mkdir()
                self.w=P();assert l.atlas_mount_witness_open(os.fsencode(self.internal),C.byref(self.w))==0
                fd=l.atlas_mount_witness_dup_fd(self.w);assert fd>=0
                self.b=Store.__new__(Store);self.b.l=l;self.b.s=P();self.b.cb=HOOK();self.b.backend=Backend()
                br=(C.c_uint16*len(blocked))(*blocked)
                try:
                    self.b.code=l.atlas_store_open_guarded(fd,3,br,len(br),None,0,self.b.cb,None,guard,self.w,C.byref(self.b.s))
                    assert self.b.code==0
                finally:os.close(fd)
                assert l.atlas_store_backend(self.b.s,C.byref(self.b.backend))==0
                self.x=P();self.trigger=None;self.calls=0
                @GUARD
                def g(_,fd):
                    self.calls+=1
                    try:
                        a=os.fstat(fd);b=self.ext.stat()
                        if (a.st_dev,a.st_ino)!=(b.st_dev,b.st_ino):return errno.ESTALE
                        return self.trigger(self.ext) if self.trigger else 0
                    except OSError:return errno.ESTALE
                self.g=g
                fd=os.open(self.ext,os.O_RDONLY|os.O_DIRECTORY)
                try:assert l.atlas_vfat_exchange_open_guarded(fd,self.g,None,C.byref(self.x)).code==OK
                finally:os.close(fd)
            def close(self):
                l.atlas_vfat_exchange_close(self.x);self.b.close();l.atlas_mount_witness_close(self.w)
            def export(self,source,dest,receipt=None):
                out=Export();r=l.atlas_vfat_interchange_export(self.b.s,C.byref(rcp(receipt or self.original.receipt)),source,self.x,dest,C.byref(out))
                assert r==out.phase
                return out
            def replace_export(self,source,dest,expected,receipt=None):
                out=Export();r=l.atlas_vfat_interchange_export_replace(self.b.s,C.byref(rcp(receipt or self.original.receipt)),source,self.x,dest,expected,len(expected),C.byref(out))
                assert r==out.phase
                return out
            def prepare(self,name,expected=None,capacity=MAX):
                buf=C.create_string_buffer(b"?"*capacity,capacity);n=C.c_size_t(999);digest=(C.c_uint8*32)(*([123]*32))
                res=l.atlas_vfat_interchange_prepare_import(self.x,name,expected,buf,capacity,C.byref(n),digest)
                if res.code:assert n.value==0 and buf.raw==b"?"*capacity and not any(digest)
                return res,buf.raw[:n.value],bytes(digest)
        p0=Pair("roundtrip")
        out=p0.export(b"BIG.BIN",b"PCBIG.BIN")
        assert out.phase==0 and out.source.code==0 and out.destination.code==OK and out.length==MAX
        assert bytes(out.digest)==hashlib.sha256(p0.big).digest() and (p0.ext/"PCBIG.BIN").read_bytes()==p0.big
        assert pyr(out.source.receipt)==p0.original.receipt
        out=p0.export(b"EMPTY.BIN",b"EMPTY.BIN")
        assert out.phase==0 and out.length==0 and (p0.ext/"EMPTY.BIN").read_bytes()==b""
        out=p0.export(b"A.TXT",b"PCBIG.BIN")
        assert out.phase==2 and out.destination.code==EXISTS and (p0.ext/"PCBIG.BIN").read_bytes()==p0.big
        # A PC-provided fixture reaches the real journaled native RPC.
        source=bytes(range(256))*2+b"!!!";(p0.ext/"PC.BAS").write_bytes(source)
        res,data,digest=p0.prepare(b"PC.BAS",hashlib.sha256(source).digest())
        assert res.code==OK and data==source and digest==hashlib.sha256(source).digest()
        old=p0.image.read()
        with J(l,p0.journal,NEW) as j,Client(l,j,p0.b) as a:
            assert a.bind(old.receipt)=="OK"
            tx=a.fill("IMPORTED.BAS",data);q=a.call(COMMIT,txid=tx)
            assert q["code"]=="OK" and q["outcome"]=="COMMITTED"
            new=p0.image.read();assert new.image==build_image({"A.TXT":b"original","BIG.BIN":p0.big,"EMPTY.BIN":b"","IMPORTED.BAS":source})
            assert j.snapshot()["phase"]==RESOLVED and j.snapshot()["observed"]==new.receipt
            assert a.finish()==AJ_OK
        assert (p0.ext/"PC.BAS").read_bytes()==source and p0.image.read_retained(old.receipt)==old
        out=p0.export(b"A.TXT",b"STALE",receipt=old.receipt)
        assert out.phase==1 and out.source.code==CODE["STALE_GENERATION"] and not (p0.ext/"STALE").exists()
        out=p0.export(b"IMPORTED.BAS",b"BACK.BAS",receipt=new.receipt)
        assert out.phase==0 and (p0.ext/"BACK.BAS").read_bytes()==source
        res,data,_=p0.prepare(b"PC.BAS",b"x"*32)
        assert res.code==VERIFY and not data
        res,_,_=p0.prepare(b"MISSING");assert res.code==NOT_FOUND
        # Caller may reuse an expected digest buffer for the returned digest.
        samehash=(C.c_uint8*32).from_buffer_copy(hashlib.sha256(source).digest());buf=C.create_string_buffer(515);n=C.c_size_t()
        res=l.atlas_vfat_interchange_prepare_import(p0.x,b"PC.BAS",samehash,buf,515,C.byref(n),samehash)
        assert res.code==OK and buf.raw==source and n.value==515 and bytes(samehash)==hashlib.sha256(source).digest()
        assert p0.image.read()==new;p0.close();cases+=1
        p0=Pair("missing")
        out=p0.export(b"DOESNOT.EXIST",b"NO.TXT")
        assert out.phase==1 and out.source.code==CODE["ACCESS"] and out.source.os_errno==errno.ENOENT and not list(p0.ext.iterdir())
        # Store API must not leak even a byte on capacity failure.
        result=Result();buf=C.create_string_buffer(b"????",4);n=C.c_size_t(123)
        code=l.atlas_store_read_file(p0.b.s,C.byref(rcp(p0.original.receipt)),b"BIG.BIN",buf,4,C.byref(n),C.byref(result))
        assert code==CODE["BAD_LENGTH"] and n.value==0 and buf.raw==b"????"
        # Matching generation number alone is not an immutable receipt.
        forged=rcp(p0.original.receipt);forged.digest[0]^=1
        out=Export();assert l.atlas_vfat_interchange_export(p0.b.s,C.byref(forged),b"A.TXT",p0.x,b"FORGED",C.byref(out))==1
        assert out.source.code==CODE["STALE_GENERATION"] and not list(p0.ext.iterdir())
        with Store(l,p0.internal) as unsafe:
            out=Export()
            assert l.atlas_vfat_interchange_export(unsafe.s,C.byref(rcp(p0.original.receipt)),b"A.TXT",p0.x,b"UNSAFE",C.byref(out))==1
            assert out.source.code==CODE["ACCESS"] and not list(p0.ext.iterdir())
        p0.close();cases+=1
        p0=Pair("blocked",blocked=(2,))
        out=p0.export(b"A.TXT",b"NO.TXT")
        assert out.phase==1 and out.source.code==CODE["BLOCKED_READ"] and out.source.lba==2
        assert not list(p0.ext.iterdir());p0.close();cases+=1
        p0=Pair("source-swap")
        olddir=p0.internal.with_suffix(".old");p0.internal.rename(olddir);p0.internal.mkdir(mode=0o700)
        out=p0.export(b"A.TXT",b"NO.TXT")
        assert out.phase==1 and out.source.code==CODE["ACCESS"] and not list(p0.ext.iterdir())
        p0.close();cases+=1
        p0=Pair("dest-loss")
        p0.trigger=lambda root:errno.ESTALE if (root/"ATLASNEW.TMP").exists() else 0
        out=p0.export(b"A.TXT",b"NO.TXT")
        assert out.phase==2 and out.destination.code==RECOVERY and out.length==8
        assert not (p0.ext/"NO.TXT").exists() and p0.image.read()==p0.original
        p0.close();cases+=1
        p0=Pair("import-loss")
        (p0.ext/"DATA.BIN").write_bytes(p0.big)
        start=p0.calls;p0.trigger=lambda _:errno.ESTALE if p0.calls>start+6 else 0
        res,data,_=p0.prepare(b"DATA.BIN")
        assert res.code==LOST and not data and p0.image.read()==p0.original
        p0.close();cases+=1
        p0=Pair("replace-export")
        target=p0.ext/"PC.TXT";target.write_bytes(b"old external")
        out=p0.replace_export(b"A.TXT",b"PC.TXT",b"old external")
        assert out.phase==0 and target.read_bytes()==b"original" and bytes(out.digest)==hashlib.sha256(b"original").digest()
        assert p0.image.read()==p0.original and not (p0.ext/"ATLASOLD.BAK").exists()
        out=p0.replace_export(b"A.TXT",b"PC.TXT",b"wrong old")
        assert out.phase==2 and out.destination.code==VERIFY and target.read_bytes()==b"original" and out.length==8
        forged=rcp(p0.original.receipt);forged.digest[0]^=1
        out=Export();assert l.atlas_vfat_interchange_export_replace(p0.b.s,C.byref(forged),b"A.TXT",p0.x,b"PC.TXT",b"original",8,C.byref(out))==1
        assert out.source.code==CODE["STALE_GENERATION"] and target.read_bytes()==b"original"
        p0.close();cases+=1
        p0=Pair("replace-blocked",blocked=(2,));target=p0.ext/"PC.TXT";target.write_bytes(b"old external")
        out=p0.replace_export(b"A.TXT",b"PC.TXT",b"old external")
        assert out.phase==1 and out.source.code==CODE["BLOCKED_READ"] and target.read_bytes()==b"old external"
        p0.close();cases+=1
        p0=Pair("replace-loss");target=p0.ext/"PC.TXT";target.write_bytes(b"old external")
        p0.trigger=lambda root:errno.ESTALE if (root/"ATLASOLD.BAK").exists() else 0
        out=p0.replace_export(b"A.TXT",b"PC.TXT",b"old external")
        assert out.phase==2 and out.destination.code==9 and out.length==8
        assert not target.exists() and (p0.ext/"ATLASNEW.TMP").read_bytes()==b"original" and (p0.ext/"ATLASOLD.BAK").read_bytes()==b"old external"
        assert p0.image.read()==p0.original
        p0.close();cases+=1
        print(f"PASS {cases} actual C interchange groups: 4 MiB export, verified import staging and existing durable native RPC, stale/blocked/lost/refusal")
if __name__=="__main__":main()

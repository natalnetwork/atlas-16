"""Private host capture tests; independent SHA oracle and existing real FWR wire."""
import argparse,ctypes as C,hashlib,subprocess,tempfile
from pathlib import Path
from test_atlas_file_rpc import ROOT,Rcp,Ingress,BOOT,LEASE,CODE,Adapter,build,load,rcp,GenerationStore,build_image,parse_image,BEGIN,CHUNK,COMMIT,RELEASE
P=C.c_void_p
class Seal(C.Structure):
    _fields_=[("snapshot",C.c_uint64),("length",C.c_uint32),("digest",C.c_uint8*32)]
def bind(l):
    args=[P,C.POINTER(Ingress),C.POINTER(Rcp)]
    specs={"open":[C.POINTER(Ingress),C.POINTER(Rcp),C.POINTER(P)],
           "begin":args+[C.c_uint32,C.POINTER(C.c_uint64)],
           "append":args+[C.c_uint64,C.c_uint32,P,C.c_size_t],
           "seal":args+[C.c_uint64,C.POINTER(Seal)],
           "read":args+[C.c_uint64,C.c_uint32,P,C.c_size_t],
           "release":args+[C.c_uint64],"revoke":[P],"close":[P]}
    for name,types in specs.items():
        f=getattr(l,"atlas_doc_capture_"+name);f.argtypes=types;f.restype=None if name in ("revoke","close") else C.c_uint16
    return l
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_document_capture.c")
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);so=d/"capture.so"
        subprocess.run(["cc","-O2","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-fPIC","-shared","-I",str(ROOT/"Software/tools"),str(a.source),"-lcrypto","-o",str(so)],check=True)
        l=bind(C.CDLL(str(so)))
        GenerationStore.initialize(d/"volume",build_image({"A.TXT":b"old"}))
        st=GenerationStore(d/"volume");prior=rcp(st.read().receipt);g=Ingress(BOOT,LEASE,1)
        n=0
        def eq(actual,expected):
            nonlocal n
            assert actual==CODE[expected],(actual,expected);n+=1
        def opening(ingress=g,receipt=None):
            h=P();eq(l.atlas_doc_capture_open(C.byref(ingress),C.byref(receipt or prior),C.byref(h)),"OK");assert h
            return h
        def invoke(name,h,*args,ig=g,r=None):
            return getattr(l,"atlas_doc_capture_"+name)(h,C.byref(ig),C.byref(r or prior),*args)
        h=opening()
        try:
            t=C.c_uint64(999)
            eq(invoke("begin",h,4194305,C.byref(t)),"BAD_LENGTH");assert t.value==0
            data=bytearray((i*73+11)&255 for i in range(515));expected=bytes(data)
            eq(invoke("begin",h,len(data),C.byref(t)),"OK");first=t.value;assert first
            second=C.c_uint64();eq(invoke("begin",h,0,C.byref(second)),"BUSY")
            meta=Seal();meta.snapshot=123;buf=C.create_string_buffer(b"X"*515,515)
            eq(invoke("seal",h,t.value,C.byref(meta)),"INCOMPLETE");assert meta.snapshot==123
            eq(invoke("read",h,t.value,0,buf,1),"INCOMPLETE");assert bytes(buf)==b"X"*515
            raw=(C.c_char*len(data)).from_buffer(data)
            eq(invoke("append",h,t.value,1,raw,1),"BAD_OFFSET")
            eq(invoke("append",h,t.value,0,raw,513),"BAD_CHUNK")
            eq(invoke("append",h,t.value,0,raw,512),"OK")
            eq(invoke("append",h,t.value,0,raw,512),"BAD_OFFSET")
            eq(invoke("append",h,t.value,512,C.byref(raw,512),4),"BAD_CHUNK")
            eq(invoke("append",h,t.value,512,C.byref(raw,512),3),"OK")
            data[:]=b"\x00"*len(data)
            eq(invoke("seal",h,t.value,C.byref(meta)),"OK")
            assert meta.snapshot==t.value and meta.length==515 and bytes(meta.digest)==hashlib.sha256(expected).digest()
            eq(invoke("append",h,t.value,0,raw,1),"TERMINAL")
            eq(invoke("read",h,t.value,0,buf,513),"BAD_CHUNK")
            eq(invoke("read",h,t.value,513,buf,3),"BAD_OFFSET")
            eq(invoke("read",h,t.value,0,buf,512),"OK")
            eq(invoke("read",h,t.value,512,C.byref(buf,512),3),"OK");assert bytes(buf)==expected
            buf[0]=b"\x00";eq(invoke("read",h,t.value,0,buf,1),"OK");assert buf[0]==bytes([expected[0]])
            again=Seal();eq(invoke("seal",h,t.value,C.byref(again)),"OK");assert bytes(again.digest)==bytes(meta.digest)
            # Feed exact immutable source to existing independent FWR transaction.
            rpc=d/"rpc.so";build(rpc);adapter=Adapter(load(rpc),st)
            try:
                assert adapter.bind()=="OK"
                b=adapter.call(BEGIN,name=b"NEW.TXT",offset=meta.length,payload=bytes(meta.digest),flags=0)
                assert b["code"]=="OK"
                for i in range(0,meta.length,512):
                    count=min(512,meta.length-i);piece=C.create_string_buffer(count)
                    eq(invoke("read",h,t.value,i,piece,count),"OK")
                    assert adapter.call(CHUNK,txid=b["txid"],offset=i,payload=bytes(piece))["code"]=="OK"
                result=adapter.call(COMMIT,txid=b["txid"]);assert result["outcome"]=="COMMITTED" and result["code"]=="OK"
                assert adapter.calls==1;assert adapter.call(RELEASE,txid=b["txid"])["code"]=="OK"
                assert st.read().image==build_image({"A.TXT":b"old","NEW.TXT":expected})
            finally:adapter.close()
            # Fresh trusted receipt invalidates the old capture immediately and forever.
            after=rcp(st.read().receipt);eq(invoke("read",h,t.value,0,buf,1,r=after),"STALE_GENERATION")
            eq(invoke("read",h,t.value,0,buf,1),"STALE_GRANT")
        finally:l.atlas_doc_capture_close(h)
        # Exact lifetime and sequential capability tests with current trusted generation.
        prior=after
        h=opening()
        try:
            t=C.c_uint64();eq(invoke("begin",h,0,C.byref(t)),"OK");first=t.value
            meta=Seal();eq(invoke("seal",h,t.value,C.byref(meta)),"OK")
            assert bytes(meta.digest)==hashlib.sha256(b"").digest()
            eq(invoke("release",h,t.value),"OK");eq(invoke("seal",h,t.value,C.byref(meta)),"STALE_TRANSACTION")
            eq(invoke("begin",h,4*1024*1024,C.byref(t)),"OK");assert t.value>first
            eq(invoke("seal",h,first,C.byref(meta)),"STALE_TRANSACTION")
            payload=bytes((i*53+7)&255 for i in range(512));oracle=hashlib.sha256()
            for i in range(0,4*1024*1024,512):
                eq(invoke("append",h,t.value,i,payload,512),"OK");oracle.update(payload)
            eq(invoke("seal",h,t.value,C.byref(meta)),"OK");assert bytes(meta.digest)==oracle.digest()
            for i in range(0,4*1024*1024,512):
                out=C.create_string_buffer(512);eq(invoke("read",h,t.value,i,out,512),"OK");assert bytes(out)==payload
            forged=Ingress(g.boot,g.lease+1,g.owner)
            eq(invoke("read",h,t.value,0,out,1,ig=forged),"STALE_GRANT")
            eq(invoke("read",h,t.value,0,out,1),"STALE_GRANT")
        finally:l.atlas_doc_capture_close(h)
        h=opening()
        l.atlas_doc_capture_revoke(h);eq(invoke("begin",h,0,C.byref(t)),"STALE_GRANT");l.atlas_doc_capture_close(h)
        # Exact identity/receipt mismatch, even with unchanged generation.
        for mode in ("boot","lease","owner","digest","name","sectors"):
            h=opening();eq(invoke("begin",h,0,C.byref(t)),"OK")
            other=Ingress(g.boot,g.lease,g.owner);other_receipt=Rcp.from_buffer_copy(bytes(prior))
            if mode=="boot":other.boot+=1
            if mode=="lease":other.lease+=1
            if mode=="owner":other.owner+=1
            if mode=="digest":other_receipt.digest[0]^=1
            if mode=="name":other_receipt.image_name=b"changed"
            if mode=="sectors":other_receipt.sectors+=1
            eq(invoke("seal",h,t.value,C.byref(meta),ig=other,r=other_receipt),
               "STALE_GRANT" if mode in ("boot","lease","owner") else "STALE_GENERATION")
            eq(invoke("seal",h,t.value,C.byref(meta)),"STALE_GRANT")
            l.atlas_doc_capture_close(h)
        badg=Ingress(g.boot,0,g.owner);h=P()
        eq(l.atlas_doc_capture_open(C.byref(badg),C.byref(prior),C.byref(h)),"BAD_OWNER");assert not h
        badr=Rcp.from_buffer_copy(bytes(prior));badr.image_name=b"../../host"
        eq(l.atlas_doc_capture_open(C.byref(g),C.byref(badr),C.byref(h)),"BAD_RECEIPT");assert not h
        h=opening();eq(invoke("begin",h,1,C.byref(t)),"OK")
        prev=t.value;eq(invoke("release",h,t.value),"OK");eq(invoke("begin",h,0,C.byref(t)),"OK");assert t.value>prev
        l.atlas_doc_capture_close(h)
        print(f"PASS {n} capture checks, 4 MiB immutable SHA/readback; actual FWR synthetic image SAVE")
if __name__=="__main__":main()

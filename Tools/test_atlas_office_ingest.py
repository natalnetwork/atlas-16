"""Bounded private code-witness + state stream; actual RTL projection inputs."""
import argparse,ctypes as C,hashlib,struct,tempfile,subprocess,os
from pathlib import Path
from test_atlas_app_state_capture import P,Result
from test_atlas_file_rpc import ROOT,Ingress,Rcp,rcp,GenerationStore,build_image,CODE
from test_atlas_office_projection_store import samples

def bind(l):
    base=[P,C.POINTER(Ingress),C.POINTER(Rcp)]
    for f,args,ret in [
        ('open',[C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint8,C.POINTER(P)],C.c_uint16),
        ('append',base+[C.c_uint32,P,C.c_size_t],C.c_uint16),
        ('seal',base,Result),
        ('read',base+[C.c_uint64,C.c_uint32,P,C.c_size_t],C.c_uint16),
        ('release',base+[C.c_uint64],C.c_uint16),
        ('close',[P],None)]:
        fn=getattr(l,'atlas_office_ingest_'+f);fn.argtypes=args;fn.restype=ret
    return l

def main():
    a=argparse.ArgumentParser();a.add_argument('sheet',type=Path);a.add_argument('db',type=Path);a.add_argument('db2',type=Path);x=a.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=ROOT/'Software/tools';so=d/'lib.so'
        subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-I'+str(src),
            *(str(src/n) for n in ('atlas_document_capture.c','atlas_app_state_codec.c','atlas_app_state_capture.c')),os.environ.get('ATLAS_OFFICE_INGEST_SOURCE',str(src/'atlas_office_ingest.c')),
            '-lcrypto','-o',str(so)],check=True)
        l=bind(C.CDLL(str(so)))
        r=rcp(GenerationStore.initialize(d/'image',build_image({'README.TXT':b'Atlas16'})).read().receipt)
        g=Ingress(1,2,77)
        def eq(c,w):assert c==CODE[w],(c,w)
        def op(name,h,*args,ig=g,rr=r):return getattr(l,'atlas_office_ingest_'+name)(h,C.byref(ig),C.byref(rr),*args)
        def opening(profile):
            h=P();eq(l.atlas_office_ingest_open(C.byref(g),C.byref(r),profile,C.byref(h)),'OK');return h
        def no(res,code,codec=False):
            eq(res.code,code);assert bool(res.codec_status)==codec and res.kind==res.seal.snapshot==res.seal.length==0
            assert bytes(res.seal.digest)==bytes(32)
        def feed(h,raw):
            off=0;chunks=0
            while off<len(raw):
                n=min((511,1,512,127,509)[chunks%5],len(raw)-off)
                eq(op('append',h,off,bytes(raw[off:off+n]),n),'OK');off+=n;chunks+=1
            return chunks
        h=P();eq(l.atlas_office_ingest_open(C.byref(g),C.byref(r),0,C.byref(h)),'INVALID_REQUEST');assert not h
        counts=0
        for profile,(name,img,state,payload,kind) in enumerate(samples((x.sheet,x.db,x.db2)),1):
            h=opening(profile);raw=img+state
            try:
                no(op('seal',h),'INCOMPLETE')
                out=C.create_string_buffer(b'X'*62,62)
                eq(op('read',h,1,0,out,1),'INCOMPLETE');assert out.raw==b'X'*62
                eq(op('append',h,0,raw[:513],513),'BAD_CHUNK')
                eq(op('append',h,1,raw[:1],1),'BAD_OFFSET')
                eq(op('append',h,0,raw[:1],0),'BAD_CHUNK')
                counts+=feed(h,raw)
                eq(op('append',h,len(raw),b'x',1),'BAD_CHUNK')
                eq(op('append',h,0,b'x',1),'BAD_OFFSET')
                res=op('seal',h);eq(res.code,'OK');assert res.kind==kind and res.seal.length==len(payload)
                assert bytes(res.seal.digest)==hashlib.sha256(payload).digest()
                again=op('seal',h);assert again.seal.snapshot==res.seal.snapshot and bytes(again.seal.digest)==bytes(res.seal.digest)
                eq(op('append',h,len(raw),b'x',1),'TERMINAL')
                eq(op('read',h,res.seal.snapshot+1,0,out,1),'STALE_TRANSACTION')
                eq(op('read',h,res.seal.snapshot,0,out,len(payload)),'OK');assert out.raw[:len(payload)]==payload
                eq(op('read',h,res.seal.snapshot,len(payload),out,1),'BAD_OFFSET')
                eq(op('release',h,res.seal.snapshot),'OK');no(op('seal',h),'STALE_GRANT')
            finally:l.atlas_office_ingest_close(h)
            h=opening(profile)
            try:
                bad=bytearray(raw);bad[len(img)-1]^=1;feed(h,bad)
                no(op('seal',h),'INVALID_REQUEST',True);no(op('seal',h),'STALE_GRANT')
            finally:l.atlas_office_ingest_close(h)
            h=opening(profile)
            try:
                bad=bytearray(raw);bad[-2]^=1;feed(h,bad)
                no(op('seal',h),'INVALID_REQUEST',True);no(op('seal',h),'STALE_GRANT')
            finally:l.atlas_office_ingest_close(h)
            for field in ('boot','lease','owner','receipt'):
                h=opening(profile)
                try:
                    eq(op('append',h,0,raw[:512],512),'OK')
                    other=Ingress(g.boot,g.lease,g.owner);rr=Rcp.from_buffer_copy(bytes(r))
                    if field=='receipt':rr.digest[0]^=1
                    else:setattr(other,field,getattr(other,field)+1)
                    eq(op('append',h,512,raw[512:1024],512,ig=other,rr=rr),
                       'STALE_GENERATION' if field=='receipt' else 'STALE_GRANT')
                    no(op('seal',h),'STALE_GRANT')
                finally:l.atlas_office_ingest_close(h)
        print('PASS three actual RTL code/state fixtures,',counts,'ordered chunks, private typed outputs, bad code/state/scope/offset/replay refused')
if __name__=='__main__':main()

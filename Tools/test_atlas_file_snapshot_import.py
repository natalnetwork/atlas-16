#!/usr/bin/env python3
"""Real durable AtlasFS path from immutable source snapshot, no hardware."""
import ctypes as C
import errno
import hashlib
from pathlib import Path
import tempfile
import time
from test_atlas_file_store import build,load,Store,Client
from test_atlas_file_journal import J,NEW,OK,RESOLVED
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,decode,Ingress,PHASE,BEGIN

class ImportResult(C.Structure):
    _fields_=[('code',C.c_int),('frames',C.c_uint32),('last_reply',C.c_uint8*124)]

def main():
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);lib=d/'import.so';build(lib,flags=(str(ROOT/'Software/tools/atlas_file_snapshot_import.c'),))
        l=load(lib);f=l.atlas_file_snapshot_import
        f.argtypes=[C.c_void_p,C.POINTER(Ingress),C.c_uint32,C.c_char_p,C.c_void_p,C.c_size_t,C.c_void_p,C.POINTER(ImportResult)]
        f.restype=C.c_int
        desc=l.atlas_file_snapshot_import_description;desc.argtypes=[C.c_int];desc.restype=C.c_char_p
        assert b'do not retry' in desc(6) and b'no import transaction started' in desc(7)
        assert len({desc(i) for i in range(8)})==8
        def invoke(a,name,payload,digest=None,epoch=None,ingress=None,length=None):
            out=ImportResult();digest=hashlib.sha256(payload).digest() if digest is None else digest
            r=f(a.s,C.byref(ingress or a.g),a.epoch if epoch is None else epoch,name,payload,len(payload) if length is None else length,digest,C.byref(out))
            assert r==out.code
            return r,out.frames,decode(bytes(out.last_reply)) if any(out.last_reply) else None
        def pair(tag):
            p=d/tag;p.mkdir();jr=p/'journal';jr.mkdir(mode=0o700)
            return p,jr,GenerationStore.initialize(p/'store',build_image({'ORIGINAL.TXT':b'original'}))
        cases=0
        for tag,payload in [('small',bytes(range(256))*2+b'123'),('empty',b''),('max',bytes(range(256))*16384)]:
            p,jr,s=pair(tag);old=s.read()
            with J(l,jr,NEW) as j,Store(l,p/'store') as b,Client(l,j,b) as a:
                assert a.bind(old.receipt)=='OK'
                code,n,q=invoke(a,b'IMPORTED.BIN',payload)
                assert code==0 and n==(len(payload)+511)//512+2 and q['code']=='OK' and q['outcome']=='COMMITTED'
                new=s.read();assert new.image==build_image({'ORIGINAL.TXT':b'original','IMPORTED.BIN':payload})
                assert j.snapshot()['phase']==RESOLVED and j.snapshot()['observed']==new.receipt
                assert s.read_retained(old.receipt)==old
                assert a.finish()==OK
            cases+=1
        p,jr,s=pair('refusals');old=s.read()
        with J(l,jr,NEW) as j,Store(l,p/'store') as b,Client(l,j,b) as a:
            assert a.bind(old.receipt)=='OK'
            assert invoke(a,b'X.BIN',b'data',b'x'*32)==(2,0,None)
            assert invoke(a,b'../X',b'data')==(1,0,None)
            assert invoke(a,b'X.BIN',b'data',length=4*1024*1024+1)==(1,0,None)
            assert invoke(a,b'X.BIN',b'data',ingress=Ingress(a.g.boot,a.g.lease+1,a.g.owner))==(3,0,None)
            r,n,q=invoke(a,b'X.BIN',b'data',epoch=a.epoch+1);assert (r,n,q['code'])==(3,1,'STALE_GRANT')
            r,n,q=invoke(a,b'ORIGINAL.TXT',b'data');assert (r,n,q['code'])==(3,1,'EXISTS')
            raw=a.wire(BEGIN,name=b'OTHER.BIN',offset=1,payload=hashlib.sha256(b'x').digest());response=C.create_string_buffer(124)
            assert l.atlas_durable_exchange(a.s,C.byref(a.g),time.monotonic_ns()//1000000,raw,len(raw),response,124)==0
            assert decode(response.raw)['code']=='OK'
            assert invoke(a,b'X.BIN',b'data')==(3,0,None)
            assert s.read()==old
        cases+=1
        p,jr,s=pair('blocked');old=s.read()
        with J(l,jr,NEW) as j,Store(l,p/'store',blocked_write=(3,)) as b,Client(l,j,b) as a:
            assert a.bind(old.receipt)=='OK'
            r,n,q=invoke(a,b'X.BIN',b'new file')
            assert (r,n,q['code'],q['outcome'],q['lba'])==(5,3,'BLOCKED_WRITE','UNCHANGED',3)
            assert s.read()==old and a.finish()==OK
        cases+=1
        p,jr,s=pair('unknown');old=s.read();hits=[]
        def hook(_,kind,phase,lba,attempt):
            if kind==0 and phase==PHASE['pointer-replaced']:
                hits.append(1);return errno.EIO
            return 0
        with J(l,jr,NEW) as j,Store(l,p/'store',hook=hook) as b,Client(l,j,b) as a:
            assert a.bind(old.receipt)=='OK'
            r,n,q=invoke(a,b'X.BIN',b'new file')
            assert (r,n,q['outcome'])==(6,3,'UNKNOWN') and len(hits)==1
            assert invoke(a,b'X.BIN',b'new file')==(3,0,None) and len(hits)==1
            assert s.read_retained(old.receipt)==old
        cases+=1
        # Linker fault fixture: kernel random unavailable before BEGIN.
        stub=d/'entropy.c';stub.write_text('#include <sys/types.h>\n#include <errno.h>\n#include <stddef.h>\nssize_t __wrap_getrandom(void *b,size_t n,unsigned f){(void)b;(void)n;(void)f;errno=EAGAIN;return -1;}\n')
        lib2=d/'noentropy.so'
        build(lib2,flags=(str(ROOT/'Software/tools/atlas_file_snapshot_import.c'),str(stub),'-Wl,--wrap=getrandom'))
        l2=load(lib2);previous=f;f=l2.atlas_file_snapshot_import;f.argtypes=previous.argtypes;f.restype=previous.restype
        p,jr,s=pair('entropy');old=s.read()
        with J(l2,jr,NEW) as j,Store(l2,p/'store') as b,Client(l2,j,b) as a:
            assert a.bind(old.receipt)=='OK'
            assert invoke(a,b'X.BIN',b'new file')==(7,0,None)
            assert s.read()==old
        cases+=1
        # The real RPC executes before the transport result is lost.
        # A corrupt chunk response must stop before COMMIT; a lost
        # commit response remains uncertain even if new data is visible.
        loss=d/'loss.c'
        loss.write_text(r'''#include "atlas_file_durable.h"
#include <stdlib.h>
#include <string.h>
int __real_atlas_durable_exchange(atlas_durable *,const atlas_fwr_ingress *,uint64_t,const void *,size_t,void *,size_t);
int __wrap_atlas_durable_exchange(atlas_durable *d,const atlas_fwr_ingress *g,uint64_t t,const void *q,size_t n,void *r,size_t cap){
    int rc=__real_atlas_durable_exchange(d,g,t,q,n,r,cap);
    const char *fault=getenv("ATLAS_IMPORT_FAULT");
    if(!rc&&fault&&n==564){
        unsigned op=((const unsigned char *)q)[5];
        if(op==4&&!strcmp(fault,"commit"))return -1;
        if(op==2&&!strcmp(fault,"chunk"))((unsigned char *)r)[90]^=1;
    }
    return rc;
}
''')
        import os
        lib3=d/'loss.so'
        build(lib3,flags=(str(ROOT/'Software/tools/atlas_file_snapshot_import.c'),str(loss),'-Wl,--wrap=atlas_durable_exchange'))
        l3=load(lib3);previous=f;f=l3.atlas_file_snapshot_import;f.argtypes=previous.argtypes;f.restype=previous.restype
        for mode in ('chunk','commit'):
            p,jr,s=pair('lost-'+mode);old=s.read()
            with J(l3,jr,NEW) as j,Store(l3,p/'store') as b,Client(l3,j,b) as a:
                assert a.bind(old.receipt)=='OK'
                os.environ['ATLAS_IMPORT_FAULT']=mode
                try:r,n,q=invoke(a,b'X.BIN',b'new file')
                finally:os.environ.pop('ATLAS_IMPORT_FAULT',None)
                if mode=='chunk':
                    assert (r,n,q['op'])==(4,2,BEGIN) and s.read()==old
                else:
                    assert (r,n,q['op'])==(6,3,2) and s.read().image==build_image({'ORIGINAL.TXT':b'original','X.BIN':b'new file'})
                assert invoke(a,b'X.BIN',b'new file')==(3,0,None)
                assert s.read_retained(old.receipt)==old
            cases+=1
    print('PASS',cases,'snapshot import groups; real durable commits/refusals/uncertainty')
if __name__=='__main__':main()

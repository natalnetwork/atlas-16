"""Typed state -> real C capture -> real journaled store (regular fixtures)."""
import ctypes as C,hashlib,struct,tempfile,os
from pathlib import Path
from atlas_app import AppMachine,TEXT,START,KEY
from atlas_basic_app import compile_app
import atlas_sheet_exchange as sheet
import atlas_db_exchange as db
from test_atx3_native_event import Native,assembled,ROOT
from test_atlas_document_capture import bind as bind_capture,Seal,P
from test_atlas_file_store import build,load,Store,Client
from test_atlas_file_rpc import Ingress,Rcp,rcp,GenerationStore,build_image,CODE,COMMIT
from test_atlas_file_journal import J,NEW,OK,RESOLVED

class Result(C.Structure):
    _fields_=[('code',C.c_uint16),('codec_status',C.c_uint8),('kind',C.c_uint8),('seal',Seal)]
def bind(l):
    bind_capture(l)
    base=[P,C.POINTER(Ingress),C.POINTER(Rcp)]
    l.atlas_doc_capture_check_live.argtypes=base;l.atlas_doc_capture_check_live.restype=C.c_uint16
    l.atlas_app_state_capture_seal.argtypes=base+[P,C.c_size_t,P,C.c_size_t]
    l.atlas_app_state_capture_seal.restype=Result
    return l
def samples():
    r,l=assembled()
    defs=[('SHEET.BAS',False,'E12\nNE7\nN=A+B\n','SHEET.ASH',sheet.snapshot,sheet.encode_sheet,1),
          ('DB.BAS',False,'E11\nTR1\nE7\n','DB.ADB',db.snapshot,db.encode_db,2),
          ('DB2.BAS',True,'E22\nTR1\nE8\n','DB2.ADB',db.snapshot,db.encode_db,2)]
    for src,compact,keys,name,decode,encode,kind in defs:
        image=compile_app((ROOT/'Software/sdk'/src).read_text(),compact_bounds=True,compact_formatter=compact)
        a=AppMachine(image,TEXT);n=Native(r,l,image);n.event(START,TEXT,0,1,a)
        for ch in keys:
            v=ord(ch);a.key(v);n.event(KEY,TEXT,v,1,a)
        start=(8192,10304)[n.m.ram[166]]
        words=tuple(n.m.ram[start:start+64+n.m.mem]);assert words==a._locals+a.memory
        state=struct.pack('<'+'H'*len(words),*words)
        yield name,image,state,encode(decode(image,words)),kind

def main(sample_factory=samples,owner=1):
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=d/'store.so';src=ROOT/'Software/tools'
        build(lib,flags=(str(src/'atlas_document_capture.c'),str(src/'atlas_app_state_codec.c'),os.environ.get('ATLAS_APP_STATE_CAPTURE_SOURCE',str(src/'atlas_app_state_capture.c'))))
        l=bind(load(lib));disk=GenerationStore.initialize(d/'store',build_image({'README.TXT':b'Atlas16'}))
        jr=d/'journal';jr.mkdir(mode=0o700);prior=disk.read();expected={'README.TXT':b'Atlas16'}
        def assert_error(res,code,*,codec=False):
            assert res.code==CODE[code],(res.code,code)
            assert (res.codec_status!=0)==codec
            assert res.kind==res.seal.snapshot==res.seal.length==0 and bytes(res.seal.digest)==bytes(32)
        def open_capture(g,r):
            h=P();assert l.atlas_doc_capture_open(C.byref(g),C.byref(r),C.byref(h))==CODE['OK'];return h
        def attempt(h,g,r,image,state):
            return l.atlas_app_state_capture_seal(h,C.byref(g),C.byref(r),image,len(image),state,len(state))
        with J(l,jr,NEW) as j,Store(l,d/'store') as store,Client(l,j,store) as client:
            receipt=prior.receipt
            client.g.owner=owner
            for lease,(name,img,state,payload,kind) in enumerate(sample_factory(),1):
                assert client.bind(receipt,lease)=='OK';g=client.g;r=rcp(receipt);h=open_capture(g,r)
                try:
                    wrong=img[:-1]+bytes([img[-1]^1])
                    assert_error(attempt(h,g,r,wrong,state),'INVALID_REQUEST',codec=True)
                    i=C.create_string_buffer(img,len(img));s=C.create_string_buffer(state,len(state))
                    good=l.atlas_app_state_capture_seal(h,C.byref(g),C.byref(r),i,len(img),s,len(state))
                    assert good.code==0 and good.codec_status==0 and good.kind==kind and good.seal.snapshot==1
                    assert good.seal.length==len(payload) and bytes(good.seal.digest)==hashlib.sha256(payload).digest()
                    C.memset(i,0,len(img));C.memset(s,0,len(state))
                    assert_error(attempt(h,g,r,img,state),'BUSY')
                    assert_error(attempt(h,g,r,img,state[:-2]),'INVALID_REQUEST',codec=True)
                    buf=C.create_string_buffer(len(payload))
                    read=l.atlas_doc_capture_read
                    assert read(h,C.byref(g),C.byref(r),good.seal.snapshot+1,0,buf,len(payload))==CODE['STALE_TRANSACTION']
                    assert read(h,C.byref(g),C.byref(r),good.seal.snapshot,0,buf,len(payload))==0
                    assert buf.raw==payload
                    assert l.atlas_doc_capture_release(h,C.byref(g),C.byref(r),good.seal.snapshot)==0
                    assert read(h,C.byref(g),C.byref(r),good.seal.snapshot,0,buf,len(payload))==CODE['STALE_TRANSACTION']
                    t=attempt(h,g,r,img,state);assert t.code==0 and t.seal.snapshot==2
                    assert read(h,C.byref(g),C.byref(r),t.seal.snapshot,0,buf,len(payload))==0 and buf.raw==payload
                    tx=client.fill(name,buf.raw);q=client.call(COMMIT,txid=tx)
                    assert q['code']=='OK' and q['outcome']=='COMMITTED'
                    now=disk.read();expected[name]=payload
                    assert now.image==build_image(expected) and j.snapshot()['phase']==RESOLVED
                    assert client.finish()==OK
                    # Scope drift must revoke even if codec input is malformed.
                    newr=rcp(now.receipt)
                    assert_error(attempt(h,g,newr,wrong,state),'STALE_GENERATION')
                    assert_error(attempt(h,g,r,img,state),'STALE_GRANT')
                    receipt=now.receipt
                finally:l.atlas_doc_capture_close(h)
                # A stale owner/lease/boot revokes even if image is bad;
                # the previous authentic scope cannot revive the object.
                for field in ('boot','lease','owner'):
                    h=open_capture(g,newr)
                    try:
                        other=Ingress(g.boot,g.lease,g.owner);setattr(other,field,getattr(other,field)+1)
                        assert_error(attempt(h,other,newr,b'x',b'y'),'STALE_GRANT')
                        assert_error(attempt(h,g,newr,img,state),'STALE_GRANT')
                    finally:l.atlas_doc_capture_close(h)
        assert disk.read_retained(prior.receipt)==prior and disk.read().image==build_image(expected)
        print('PASS 3 actual native typed snapshots sealed and stored through C journal; invalid/busy/ticket/owner/generation refused, immutable bytes and prior retained')
if __name__=='__main__':main()

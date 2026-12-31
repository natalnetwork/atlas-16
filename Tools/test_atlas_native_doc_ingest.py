"""Trusted-provider bridge from actual RTL snapshot words to C/FWR.
The Python provider is a fixture, not an actual MMIO/authority mapping.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_document_capture import Seal,bind
from test_atlas_file_rpc import ROOT,Rcp,Ingress,BOOT,LEASE,CODE,Adapter,build,load,rcp,GenerationStore,build_image,BEGIN,CHUNK,COMMIT,RELEASE
from atlas_edit_app import editor_image
P=C.c_void_p
class Record(C.Structure):
    _fields_=[('ingress',Ingress),('receipt',Rcp),('writer_digest',C.c_uint8*32),('version',C.c_uint32),*((s,C.c_uint16) for s in ('active_mode','active_bank','marker','frozen','exclusive','scrubbed','owner','mode','bank','length'))]
Inspect=C.CFUNCTYPE(C.c_int,P,C.POINTER(Record))
Read=C.CFUNCTYPE(C.c_int,P,C.c_uint32,C.c_uint16,C.c_uint16,C.POINTER(C.c_uint16))
Drop=C.CFUNCTYPE(C.c_int,P,C.c_uint32)
class Provider(C.Structure):_fields_=[('context',P),('inspect',Inspect),('read_words',Read),('release',Drop)]

def vectors(path):
    lines=path.read_text().splitlines();assert len(lines)==20
    for a,b in zip(lines[::2],lines[1::2]):
        lo,hi,n,owner,mode,bank=[int(s,16) for s in a.split()];words=[int(s,16) for s in b.split()];assert len(words)==512
        data=struct.pack('<512H',*words);assert n<=1024 and all(x==0 for x in data[n:]);assert owner==77
        yield lo+(hi<<16),n,mode,bank,words,data[:n]

def main():
    p=argparse.ArgumentParser();p.add_argument('--native-dump',type=Path,required=True);p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_native_doc_ingest.c');a=p.parse_args()
    native=list(vectors(a.native_dump));pin=hashlib.sha256(editor_image(writer=True)).digest();digest=(C.c_uint8*32).from_buffer_copy(pin)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);so=d/'capture.so';src=ROOT/'Software/tools'
        subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-I',str(src),str(src/'atlas_document_capture.c'),str(a.source),'-lcrypto','-o',str(so)],check=True)
        l=bind(C.CDLL(str(so)));l.atlas_native_doc_ingest_open.argtypes=[C.POINTER(Ingress),C.POINTER(Rcp),C.POINTER(C.c_uint8),C.POINTER(Provider),C.POINTER(P)];l.atlas_native_doc_ingest_open.restype=C.c_uint16
        l.atlas_native_doc_ingest_take.argtypes=[P,C.POINTER(P),C.POINTER(Seal),C.POINTER(C.c_uint32)];l.atlas_native_doc_ingest_take.restype=C.c_uint16
        l.atlas_native_doc_ingest_close.argtypes=[P];l.atlas_native_doc_ingest_close.restype=None
        st=GenerationStore.initialize(d/'vol',build_image({'A.TXT':b'old'}));prior=rcp(st.read().receipt);g=Ingress(BOOT,LEASE,77);checks=0
        def eq(actual,want):
            nonlocal checks
            assert actual==CODE[want],(actual,want);checks+=1
        class Fixture:
            def __init__(self,row=native[-1],fault=None):
                self.fault=fault;self.reads=[];self.drops=0;self.queries=0;self.set(row)
                @Inspect
                def inspect(_,out):
                    self.queries+=1;r=Record.from_buffer_copy(bytes(self.record));f=self.fault
                    if f=='inspect-io':return 1
                    if f=='owner':r.ingress.owner+=1
                    if f=='lease':r.ingress.lease+=1
                    if f=='boot':r.ingress.boot+=1
                    if f=='snapshot-owner':r.owner+=1
                    if f=='active-mode':r.active_mode=3
                    if f=='active-bank':r.active_bank=2
                    if f=='receipt':r.receipt.digest[0]^=1
                    if f=='code':r.writer_digest[0]^=1
                    if f=='lock':r.exclusive=0
                    if f=='mode':r.mode=3
                    if f=='bank':r.bank^=1
                    if f=='version':r.version=0
                    if f=='length':r.length=1025
                    if f=='marker':r.marker=2
                    if f=='changed-version' and len(self.reads)==1:r.version+=1
                    if f=='changed-owner' and len(self.reads)==1:r.ingress.owner+=1
                    if f=='changed-receipt' and len(self.reads)==2:r.receipt.digest[0]^=1
                    if f=='changed-length' and len(self.reads)==1:r.length+=1
                    if f=='changed-lock' and len(self.reads)==1:r.frozen=0
                    if f=='changed-before-release' and self.queries==4:r.version+=1
                    if f=='unscrubbed' and self.drops:r.scrubbed=0
                    if f=='wrong-release-version' and self.drops:r.version+=1
                    C.memmove(out,C.byref(r),C.sizeof(r));return 0
                @Read
                def read(_,version,offset,count,out):
                    self.reads.append((version,offset,count))
                    if (version!=self.record.version or offset not in (0,256) or count!=256):return 1
                    if self.fault=='read-io' and offset==256:return 1
                    for i in range(count-(1 if self.fault=='partial-read' and offset==256 else 0)):out[i]=self.words[offset+i]
                    return 0
                @Drop
                def drop(_,version):
                    self.drops+=1
                    if version!=self.record.version or self.fault=='release-io':return 1
                    if self.fault=='unreleased':return 0
                    self.record.marker=self.record.frozen=self.record.exclusive=0;self.record.scrubbed=1
                    self.record.owner=self.record.mode=self.record.bank=self.record.length=0;self.words=[0]*512
                    return 0
                self.callbacks=(inspect,read,drop);self.p=Provider(None,*self.callbacks)
            def set(self,row):
                ver,n,mode,bank,words,_=row;self.words=words.copy();r=self.record=Record();r.ingress=g;r.receipt=prior;r.writer_digest[:]=pin;r.version=ver;r.active_mode=r.mode=mode;r.active_bank=r.bank=bank;r.marker=r.frozen=r.exclusive=1;r.owner=g.owner;r.length=n
        def opening(f):
            h=P();eq(l.atlas_native_doc_ingest_open(C.byref(g),C.byref(prior),digest,C.byref(f.p),C.byref(h)),"OK");assert h;return h
        def take(h,want):
            out=P();meta=Seal();meta.snapshot=99;ver=C.c_uint32(99);eq(l.atlas_native_doc_ingest_take(h,C.byref(out),C.byref(meta),C.byref(ver)),want)
            if want!='OK':assert not out and meta.snapshot==99 and ver.value==99
            return out,meta,ver.value
        def contents(h,meta):
            out=bytearray()
            for i in range(0,meta.length,512):
                n=min(512,meta.length-i);b=C.create_string_buffer(n);eq(l.atlas_doc_capture_read(h,C.byref(g),C.byref(prior),meta.snapshot,i,b,n),'OK');out+=bytes(b)
            return bytes(out)
        f=Fixture(native[0]);h=opening(f);saved=None
        try:
            for row in native:
                f.set(row);f.reads=[];f.drops=0
                out,meta,version=take(h,'OK');assert out and version==row[0] and meta.length==row[1] and bytes(meta.digest)==hashlib.sha256(row[-1]).digest()
                assert f.reads==[(version,0,256),(version,256,256)] and f.drops==1 and f.words==[0]*512
                assert contents(out,meta)==row[-1]
                if saved:l.atlas_doc_capture_close(saved[0])
                saved=(out,meta,row[-1])
            f.set(native[-1]);f.reads=[];f.drops=0;take(h,'STALE_TRANSACTION');assert not f.reads and not f.drops
            # Exact last native bytes, not a precomputed test string, go through FWR.
            out,meta,want=saved;rpc=d/'rpc.so';build(rpc);adapter=Adapter(load(rpc),st);adapter.ingress.owner=g.owner
            try:
                assert adapter.bind()=='OK';b=adapter.call(BEGIN,name=b'WRITER.TXT',offset=meta.length,payload=bytes(meta.digest));assert b['code']=='OK'
                data=contents(out,meta)
                for i in range(0,len(data),512):assert adapter.call(CHUNK,txid=b['txid'],offset=i,payload=data[i:i+512])['code']=='OK'
                assert adapter.call(COMMIT,txid=b['txid'])['outcome']=='COMMITTED'
                assert adapter.call(RELEASE,txid=b['txid'])['code']=='OK'
                assert st.read().image==build_image({'A.TXT':b'old','WRITER.TXT':want})
            finally:adapter.close()
        finally:
            if saved:l.atlas_doc_capture_close(saved[0])
            l.atlas_native_doc_ingest_close(h)
        failures={'inspect-io':'READ_IO','owner':'STALE_GRANT','lease':'STALE_GRANT','boot':'STALE_GRANT','snapshot-owner':'INVALID_REQUEST','active-mode':'INVALID_REQUEST','active-bank':'INVALID_REQUEST','receipt':'STALE_GENERATION','code':'BAD_DIGEST','lock':'INVALID_REQUEST','mode':'INVALID_REQUEST','bank':'INVALID_REQUEST','version':'STALE_TRANSACTION','length':'BAD_LENGTH','marker':'INVALID_REQUEST','changed-version':'STALE_TRANSACTION','changed-owner':'STALE_GRANT','changed-receipt':'STALE_GENERATION','changed-length':'STALE_TRANSACTION','changed-lock':'STALE_TRANSACTION','changed-before-release':'STALE_TRANSACTION','read-io':'READ_IO','partial-read':'BAD_CHUNK','release-io':'WRITE_IO','unreleased':'STALE_TRANSACTION','unscrubbed':'STALE_TRANSACTION','wrong-release-version':'STALE_TRANSACTION'}
        for fault,want in failures.items():
            f=Fixture(fault=fault);h=opening(f)
            try:
                take(h,want);f.fault=None;f.set(native[-1]);take(h,'STALE_GRANT')
            finally:l.atlas_native_doc_ingest_close(h)
        for data_fault in ('ascii','padding'):
            f=Fixture();f.words[0 if data_fault=='ascii' else 511]=0xffff;h=opening(f)
            try:take(h,'BAD_CHUNK');assert not f.drops;take(h,'STALE_GRANT')
            finally:l.atlas_native_doc_ingest_close(h)
        # Full 1024-byte capture, and fresh higher version after older one.
        text=(b'A\nB!'*256);row=(123,1024,2,1,list(struct.unpack('<512H',text)),text);f=Fixture(row);h=opening(f)
        try:
            out,meta,ver=take(h,'OK');assert ver==123 and contents(out,meta)==text;l.atlas_doc_capture_close(out)
            f.set((124,*row[1:]));out,meta,ver=take(h,'OK');assert ver==124;l.atlas_doc_capture_close(out)
        finally:l.atlas_native_doc_ingest_close(h)
        print(f'PASS {checks} typed results; {len(native)} real RTL snapshots, 1024-byte boundary and 29 fault variants; actual FWR regular-image SAVE')
if __name__=='__main__':main()

"""DOS2c tests: real C wire lifecycle, independent codec and POSIX backend."""
import ctypes as C
import dataclasses, errno, hashlib, os, random, struct, subprocess, sys
import tempfile, threading, unittest, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
from atlasfs import build_image, parse_image
from atlasfs_generation import GenerationStore, Receipt, TransactionError
from atlasfs_write_service import WriteService, ServiceError
from test_atlasfs_write_service import FaultIO

CODES='OK BAD_FRAME STALE_GRANT STALE_TRANSACTION STALE_GENERATION BUSY BAD_OWNER BAD_RECEIPT BAD_NAME BAD_LENGTH BAD_DIGEST BAD_REPLACE EXISTS BAD_OFFSET BAD_CHUNK INCOMPLETE TERMINAL EXPIRED UNCERTAIN MANUAL_RECONCILIATION_REQUIRED NO_UNCERTAIN IN_PROGRESS ID_EXHAUSTED CLOCK_FAULT DIGEST_MISMATCH BLOCKED_WRITE BLOCKED_READ VERIFY_MISMATCH WRITE_IO READ_IO ABORTED BACKEND_FAILURE BACKEND_OUTCOME_INVALID COMMIT_STARTED ALLOC RECONCILED HASH_FAULT ACCESS NO_SPACE WRITE_PROTECTED IMAGE_LOCKED INVALID_IMAGE INVALID_MARKER INVALID_REQUEST GENERATION_EXHAUSTED INPUT INVALID IO READ_TIMEOUT WRITE_TIMEOUT'.split()
CODE={v:i for i,v in enumerate(CODES)}
OUTCOMES='NONE COMMITTED UNCHANGED UNKNOWN PROPOSED_VISIBLE PRIOR_VISIBLE OTHER_GENERATION'.split()
OUT={v:i for i,v in enumerate(OUTCOMES)}
PHASES=['', 'lock', 'read-current', 'preflight', 'image-write', 'image-synced', 'image-readback', 'image-seal', 'image-verified', 'generation-linked', 'generation-dir-synced', 'generation-reopen', 'pointer-write', 'pointer-synced', 'pointer-readback', 'pointer-verified', 'before-commit', 'prior-recheck', 'generation-precommit-recheck', 'pointer-commit', 'pointer-replaced', 'pointer-dir-synced', 'before-final-read', 'retained-receipt', 'read-retained', 'request', 'prepare']
PHASE={v:i for i,v in enumerate(PHASES)}
REQ=564; RES=124
BEGIN,CHUNK,STATUS,COMMIT,ABORT,RELEASE=range(1,7)
BOOT=0x1432456789abcdef; LEASE=0xa111223344556677
class Rcp(C.Structure):
    _fields_=[('generation',C.c_uint64),('sectors',C.c_uint32),('image_name',C.c_char*58),('digest',C.c_uint8*32)]
class Catalog(C.Structure):
    _fields_=[('count',C.c_uint16),('names',(C.c_char*17)*256),('observed',Rcp)]
class Result(C.Structure):
    _fields_=[('code',C.c_uint16),('outcome',C.c_uint8),('phase',C.c_uint8),('attempts',C.c_uint8),('reserved',C.c_uint8),('os_errno',C.c_uint16),('lba',C.c_uint32),('affected',C.c_char*17),('receipt',Rcp)]
class Ingress(C.Structure):
    _fields_=[('boot',C.c_uint64),('lease',C.c_uint64),('owner',C.c_uint16)]
Admit=C.CFUNCTYPE(C.c_uint16,C.c_void_p,C.POINTER(Rcp),C.POINTER(Catalog))
Save=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(Rcp),C.c_char_p,C.c_int,C.POINTER(C.c_uint8),C.c_uint32,C.POINTER(Result))
Inspect=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(Result))
class Backend(C.Structure):
    _fields_=[('context',C.c_void_p),('admit',Admit),('save',Save),('inspect',Inspect)]
def rcp(receipt):
    r=Rcp();r.generation=receipt.generation;r.sectors=receipt.sectors;r.image_name=receipt.image_name.encode();r.digest[:]=bytes.fromhex(receipt.sha256)
    return r
def pyr(r):return Receipt(r.generation,r.image_name.decode('ascii'),r.sectors,bytes(r.digest).hex())
def md(data):return hashlib.sha256(data).digest()
def req(op,*,boot=BOOT,epoch=1,owner=1,txid=0,offset=0,name=b'',payload=b'',flags=0):
    assert len(name)<=16 and len(payload)<=512
    a=struct.pack('<4sBBHQIHHII16s512s',b'AFW1',1,op,flags,boot,epoch,owner,len(payload),txid,offset,name,payload)
    assert len(a)==560
    return a+struct.pack('<I',zlib.crc32(a))
def fixcrc(raw):return raw[:560]+struct.pack('<I',zlib.crc32(raw[:560]))
def decode(a):
    assert len(a)==RES and a[:4]==b'AFR1' and a[4]==1 and struct.unpack_from('<I',a,120)[0]==zlib.crc32(a[:120])
    _,_,op,code,boot,epoch,owner,outcome,state,txid,got,total,gen,sectors,digest,lba,phase,attempts,eno,name,affected=struct.unpack('<4sBBHQIHBBIIIQI32sIBBH16s16s',a[:120])
    return dict(op=op,code=CODES[code],boot=boot,epoch=epoch,owner=owner,outcome=OUTCOMES[outcome],state=state,txid=txid,got=got,total=total,gen=gen,sectors=sectors,digest=digest,lba=lba,phase=phase,attempts=attempts,errno=eno,name=name.rstrip(b'\0'),affected=affected.rstrip(b'\0'))
def load(path):
    l=C.CDLL(str(path))
    l.atlas_fwr_create.argtypes=[C.POINTER(Backend),C.c_uint64,C.c_uint32];l.atlas_fwr_create.restype=C.c_void_p
    l.atlas_fwr_destroy.argtypes=[C.c_void_p];l.atlas_fwr_destroy.restype=None
    l.atlas_fwr_bind.argtypes=[C.c_void_p,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint64,C.POINTER(C.c_uint32)];l.atlas_fwr_bind.restype=C.c_uint16
    l.atlas_fwr_exchange.argtypes=[C.c_void_p,C.POINTER(Ingress),C.c_uint64,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t];l.atlas_fwr_exchange.restype=C.c_int
    l.atlas_fwr_revoke.argtypes=[C.c_void_p,C.POINTER(Ingress)];l.atlas_fwr_revoke.restype=C.c_uint16
    l.atlas_fwr_expire.argtypes=[C.c_void_p,C.c_uint64];l.atlas_fwr_expire.restype=C.c_uint16
    l.atlas_fwr_reconcile.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];l.atlas_fwr_reconcile.restype=C.c_int
    return l
def build(out,source=None,flags=()):
    cmd=['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-pthread',*flags,'-I',str(ROOT/'Software/tools'),str(source or ROOT/'Software/tools/atlas_file_rpc.c'),'-lcrypto','-o',str(out)]
    subprocess.run(cmd,check=True)
class Adapter:
    def __init__(self,l,store,boot=BOOT):
        self.l=l;self.store=store;self.epoch=0;self.ingress=Ingress(boot,LEASE,1);self.now=0
        self.calls=0;self.admits=0;self.inspects=0;self.invalid=None;self.admit_override=None;self.inspect_override=None
        @Admit
        def admit(_,prior,out):
            self.admits+=1
            try:
                snap=self.store.read()
                if pyr(prior.contents)!=snap.receipt and self.admit_override!='ignore_stale':return CODE['STALE_GENERATION']
                entries=parse_image(snap.image).entries
                out.contents.count=len(entries);out.contents.observed=rcp(snap.receipt)
                for i,e in enumerate(entries):out.contents.names[i].value=e.name.encode()
                if self.admit_override=='duplicate':
                    out.contents.count=2;out.contents.names[0].value=b'A.TXT';out.contents.names[1].value=b'A.TXT'
                return 0
            except TransactionError as e:return CODE.get(e.kind,CODE['BACKEND_FAILURE'])
        @Save
        def save(_,prior,name,replace,data,length,out):
            self.calls+=1;r=out.contents
            if self.invalid=='return':return -1
            if self.invalid=='bad_outcome':r.outcome=99;return 0
            if self.invalid=='bad_receipt':
                r.outcome=OUT['COMMITTED'];r.code=0;r.receipt=rcp(pyr(prior.contents));r.receipt.digest[0]^=1
                return 0
            if self.invalid=='plausible_receipt':
                r.outcome=OUT['COMMITTED'];r.code=0
                r.receipt=rcp(dataclasses.replace(pyr(prior.contents),generation=prior.contents.generation+1,image_name='GEN-%016X-'%(prior.contents.generation+1)+'1'*32+'.IMG'))
                return 0
            if self.invalid=='bad_diag':
                r.outcome=OUT['UNCHANGED'];r.code=CODE['BLOCKED_WRITE'];r.affected=b'../../HOST';return 0
            try:
                p=self.store.update(pyr(prior.contents),{name.decode('ascii'):C.string_at(data,length)},replace=bool(replace))
                r.outcome=OUT['COMMITTED'];r.code=0;r.receipt=rcp(p.receipt);return 0
            except TransactionError as e:
                r.outcome=OUT[e.outcome];r.code=CODE.get(e.kind,CODE['BACKEND_FAILURE'])
                r.lba=0xffffffff if e.lba is None else e.lba;r.phase=PHASE.get(e.phase,0);r.attempts=e.attempts;r.os_errno=e.os_errno or 0
                if e.affected_file:r.affected=e.affected_file.encode()
                if e.proposed:r.receipt=rcp(e.proposed)
                return 0
            except Exception:return -1
        @Inspect
        def inspect(_,out):
            self.inspects+=1
            try:
                if self.inspect_override=='fail':out.contents.code=CODE['READ_IO'];out.contents.outcome=OUT['UNKNOWN'];return 0
                out.contents.code=0;out.contents.outcome=OUT['NONE'];out.contents.receipt=rcp(self.store.read().receipt)
                if self.inspect_override=='bad_outcome':out.contents.outcome=OUT['UNKNOWN']
                return 0
            except TransactionError as e:out.contents.code=CODE.get(e.kind,CODE['BACKEND_FAILURE']);return 0
        self.callbacks=(admit,save,inspect);self.backend=Backend(None,*self.callbacks)
        self.s=l.atlas_fwr_create(C.byref(self.backend),boot,10000)
        assert self.s
    def close(self):
        if self.s:self.l.atlas_fwr_destroy(self.s);self.s=None
    def bind(self,receipt=None,owner=None,lease=None):
        if owner is not None:self.ingress.owner=owner
        if lease is not None:self.ingress.lease=lease
        epoch=C.c_uint32(0)
        code=self.l.atlas_fwr_bind(self.s,C.byref(self.ingress),C.byref(rcp(receipt or self.store.read().receipt)),self.now,C.byref(epoch))
        if code==0:self.epoch=epoch.value
        return CODES[code]
    def request(self,raw,ingress=None,now=None):
        out=C.create_string_buffer(RES)
        code=self.l.atlas_fwr_exchange(self.s,C.byref(ingress if ingress is not None else self.ingress),self.now if now is None else now,bytes(raw),len(raw),out,RES)
        assert code==0
        return bytes(out)
    def wire(self,op,**kw):
        return req(op,**{'boot':self.ingress.boot,'epoch':self.epoch,'owner':self.ingress.owner}|kw)
    def call(self,op,**kw):return decode(self.request(self.wire(op,**kw)))
    def begin(self,name,data,replace=False):
        a=self.call(BEGIN,name=name.encode(),offset=len(data),payload=md(data),flags=int(replace))
        assert a['code']=='OK',a
        return a['txid']
    def fill(self,name,data,replace=False):
        t=self.begin(name,data,replace)
        for i in range(0,len(data),512):
            q=self.call(CHUNK,txid=t,offset=i,payload=data[i:i+512])
            assert q['code']=='OK' and q['got']==min(i+512,len(data)),q
        return t
    def revoke(self):return CODES[self.l.atlas_fwr_revoke(self.s,C.byref(self.ingress))]
    def reconcile(self):
        out=C.create_string_buffer(RES);assert self.l.atlas_fwr_reconcile(self.s,out,RES)==0
        return decode(bytes(out))
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        path=Path(cls.tmp.name)/'rpc.so'
        build(path,os.environ.get('ATLAS_RPC_SOURCE'))
        cls.l=load(path)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.initial=build_image({'A.TXT':b'initial'})
        self.io=FaultIO();self.store=GenerationStore.initialize(self.root/'c',self.initial,io=self.io)
        self.old=self.store.read();self.a=Adapter(self.l,self.store)
        self.assertEqual(self.a.bind(),'OK')
    def tearDown(self):self.a.close();self.temp.cleanup()
    def assertOld(self):self.assertEqual(self.store.read(),self.old)
    def check(self,r,code):self.assertEqual(r['code'],code,r)
    def test_roundtrip_oracle_and_native_backend(self):
        py=GenerationStore.initialize(self.root/'py',self.initial)
        ref=WriteService(py,clock=lambda:self.a.now/1000,timeout=10);g=ref.bind(1,py.read().receipt)
        data=bytes(range(256))*5+b'end'
        t=self.a.begin('A.TXT',data,True);p=ref.begin(g,'A.TXT',len(data),md(data).hex(),replace=True)
        for i in range(0,len(data),512):
            block=data[i:i+512]
            for _ in range(2):
                r=self.a.call(CHUNK,txid=t,offset=i,payload=block);self.check(r,'OK')
                self.assertEqual(r['got'],ref.chunk(g,p,i,block))
        self.assertOld();r=self.a.call(COMMIT,txid=t);pr=ref.commit(g,p)
        self.assertEqual((r['outcome'],r['code'],r['gen'],r['digest'].hex()),(pr.outcome,pr.code,pr.generation,pr.sha256))
        self.assertEqual(self.store.read().image,py.read().image)
        self.assertEqual(self.store.read_retained(self.old.receipt),self.old)
        self.assertEqual(self.a.call(COMMIT,txid=t),r);self.assertEqual(self.a.calls,1)
        self.assertEqual(self.a.call(STATUS,txid=t)|{'op':COMMIT},r)
        self.check(self.a.call(RELEASE,txid=t),'OK');self.assertEqual(self.a.bind(self.old.receipt),'STALE_GENERATION')
        self.assertEqual(self.a.bind(),'OK');self.assertNotEqual(self.a.epoch,1)
    def test_bad_frame_and_forged_ingress(self):
        t=self.a.begin('B.TXT',b'abc');valid=self.a.wire(CHUNK,txid=t,payload=b'abc')
        variants=[valid[:-1],valid+b'x',valid[:12],b'',bytes([valid[0]^1])+valid[1:],valid[:-1]+bytes([valid[-1]^1])]
        for off,val in [(4,2),(5,99),(6,2),(23,3),(32,65),(51,1),(559,1)]:
            v=bytearray(valid);v[off]=val;variants.append(fixcrc(v))
        for raw in variants:self.check(decode(self.a.request(raw)),'BAD_FRAME')
        for ingress in [Ingress(BOOT,LEASE+1,1),Ingress(BOOT,LEASE,2),Ingress(BOOT+1,LEASE,1)]:
            r=decode(self.a.request(valid,ingress=ingress));self.check(r,'STALE_GRANT');self.assertEqual((r['got'],r['total'],r['state'],r['name']),(0,0,0,b''))
        for kw in [dict(boot=BOOT+1),dict(epoch=self.a.epoch+1),dict(owner=2)]:
            self.check(self.a.call(CHUNK,txid=t,payload=b'abc',**kw),'STALE_GRANT')
        random.seed(9)
        for _ in range(1000):
            a=bytearray(random.randbytes(564));a[:4]=b'AFW1';a[4]=1
            r=decode(self.a.request(fixcrc(a),ingress=Ingress(BOOT,LEASE+1,1)))
            self.assertIn(r['code'],['BAD_FRAME','STALE_GRANT'])
        self.check(self.a.call(STATUS,txid=t),'OK');self.assertEqual(self.a.call(STATUS,txid=t)['got'],0)
        self.assertOld();self.assertEqual(self.a.calls,0)
    def test_bad_name_offset_size_and_retry(self):
        for name in [b'',b'../X',b'a.txt',b'A\0B']:
            self.check(self.a.call(BEGIN,name=name,payload=md(b'x'),offset=1),'BAD_NAME')
        self.check(self.a.call(BEGIN,name=b'X.TXT',payload=md(b''),offset=4*1024*1024+1),'BAD_LENGTH')
        self.check(self.a.call(BEGIN,name=b'A.TXT',payload=md(b'x'),offset=1),'EXISTS')
        t=self.a.begin('A.TXT',b'abc',True)
        self.check(self.a.call(COMMIT,txid=t),'INCOMPLETE')
        self.check(self.a.call(CHUNK,txid=t+1,payload=b'abc'),'STALE_TRANSACTION')
        self.check(self.a.call(CHUNK,txid=t,offset=1,payload=b'abc'),'BAD_OFFSET')
        self.check(self.a.call(CHUNK,txid=t,payload=b''),'BAD_CHUNK')
        r=self.a.call(CHUNK,txid=t,payload=b'a');self.check(r,'OK')
        self.assertEqual(self.a.call(CHUNK,txid=t,payload=b'a'),r)
        self.check(self.a.call(CHUNK,txid=t,payload=b'b'),'BAD_OFFSET')
        self.check(self.a.call(CHUNK,txid=t,offset=1,payload=b'bcx'),'BAD_CHUNK')
        self.check(self.a.call(CHUNK,txid=t,offset=1,payload=b'bc'),'OK');self.check(self.a.call(COMMIT,txid=t),'OK')
        self.assertEqual(self.a.calls,1)
    def test_digest_abort_expiry_clock_and_new_session(self):
        t=self.a.begin('B.TXT',b'abc');self.a.call(CHUNK,txid=t,payload=b'xxx')
        r=self.a.call(COMMIT,txid=t);self.check(r,'DIGEST_MISMATCH');self.assertEqual(r['outcome'],'UNCHANGED')
        self.assertEqual(self.a.call(COMMIT,txid=t),r);self.assertEqual(self.a.calls,0)
        self.check(self.a.call(RELEASE,txid=t),'OK');self.assertEqual(self.a.bind(),'OK')
        t=self.a.begin('B.TXT',b'abc');self.a.call(CHUNK,txid=t,payload=b'a');self.a.now=9999
        self.check(self.a.call(CHUNK,txid=t,payload=b'a'),'OK')
        self.check(decode(self.a.request(self.a.wire(STATUS,txid=t),now=9998)),'CLOCK_FAULT')
        self.a.now=10000;self.check(self.a.call(STATUS,txid=t),'EXPIRED');self.assertOld()
        self.assertEqual(self.a.bind(),'OK')
        t=self.a.begin('B.TXT',b'');r=self.a.call(ABORT,txid=t);self.check(r,'ABORTED')
        self.assertEqual(self.a.call(COMMIT,txid=t)|{'op':ABORT},r);self.assertEqual(self.a.calls,0)
        self.check(self.a.call(RELEASE,txid=t),'OK')
        self.assertOld()
    def test_uncertain_proposed_prior_other_and_revoke(self):
        data=b'changed';t=self.a.fill('A.TXT',data,True)
        self.io.fault='pointer-replaced'
        r=self.a.call(COMMIT,txid=t);self.assertEqual(r['outcome'],'UNKNOWN');self.assertEqual(self.a.calls,1)
        self.assertEqual(self.a.call(COMMIT,txid=t),r)
        self.check(self.a.call(RELEASE,txid=t),'UNCERTAIN');self.assertEqual(self.a.bind(),'UNCERTAIN')
        self.io.fault=None
        rr=self.a.reconcile();self.assertEqual(rr['outcome'],'PROPOSED_VISIBLE')
        self.assertEqual(self.a.call(COMMIT,txid=t),r);self.check(self.a.call(RELEASE,txid=t),'OK')
        self.assertEqual(self.a.bind(),'OK');t=self.a.fill('B.TXT',b'x')
        self.io.replace_before=True;r=self.a.call(COMMIT,txid=t);self.assertEqual(r['outcome'],'UNKNOWN')
        self.assertEqual(self.a.revoke(),'OK');self.check(self.a.call(STATUS,txid=t),'STALE_GRANT')
        self.io.replace_before=False;rr=self.a.reconcile();self.assertEqual(rr['outcome'],'PRIOR_VISIBLE')
        self.assertEqual(self.a.bind(),'OK');t=self.a.fill('C.TXT',b'y')
        self.io.fault='pointer-replaced';r=self.a.call(COMMIT,txid=t);self.assertEqual(r['outcome'],'UNKNOWN')
        self.io.fault=None;self.store.update(self.store.read().receipt,{'D.TXT':b'other'})
        rr=self.a.reconcile();self.assertEqual(rr['outcome'],'OTHER_GENERATION')
        self.assertEqual(self.a.calls,3);self.assertEqual(self.store.read_retained(self.old.receipt),self.old)
    def test_bounded_write_timeout_and_file_diagnostics(self):
        class TimeoutIO(FaultIO):
            def pwrite(self,fd,data,offset):
                raise OSError(errno.ETIMEDOUT,'injected media timeout')
        self.a.close();self.a=Adapter(self.l,GenerationStore(self.root/'c',io=TimeoutIO()))
        self.assertEqual(self.a.bind(),'OK');t=self.a.fill('A.TXT',b'new',True)
        r=self.a.call(COMMIT,txid=t)
        self.check(r,'WRITE_TIMEOUT')
        self.assertEqual((r['outcome'],r['lba'],r['phase'],r['attempts'],r['errno']),('UNCHANGED',0,PHASE['image-write'],3,errno.ETIMEDOUT))
        self.assertEqual(self.a.call(COMMIT,txid=t),r);self.assertEqual(self.a.calls,1);self.assertOld()

    def test_bad_backend_and_fencing(self):
        for mode in ['return','bad_outcome','bad_receipt','bad_diag']:
            self.a.close();self.a=Adapter(self.l,self.store);self.assertEqual(self.a.bind(),'OK')
            t=self.a.fill('B.TXT',b'x');self.a.invalid=mode
            r=self.a.call(COMMIT,txid=t);self.assertEqual(r['outcome'],'UNKNOWN',mode)
            self.assertEqual(self.a.call(COMMIT,txid=t),r);self.assertEqual(self.a.calls,1)
            self.check(self.a.call(RELEASE,txid=t),'UNCERTAIN')
            self.check(self.a.reconcile(),'MANUAL_RECONCILIATION_REQUIRED')
            self.assertOld()
    def test_actual_blocked_lba_and_stale_generation(self):
        self.a.close();blocked=GenerationStore(self.root/'c',blocked_write_lbas={2});self.a=Adapter(self.l,blocked);self.assertEqual(self.a.bind(),'OK')
        t=self.a.fill('A.TXT',b'1234',True);r=self.a.call(COMMIT,txid=t)
        self.check(r,'BLOCKED_WRITE');self.assertEqual((r['outcome'],r['lba'],r['name'],r['phase']),('UNCHANGED',2,b'A.TXT',PHASE['preflight']));self.assertOld()
        self.check(self.a.call(RELEASE,txid=t),'OK');self.a.close()
        self.a=Adapter(self.l,self.store);self.assertEqual(self.a.bind(),'OK');t=self.a.fill('B.TXT',b'x')
        other=self.store.update(self.old.receipt,{'C.TXT':b'y'})
        r=self.a.call(COMMIT,txid=t);self.check(r,'STALE_GENERATION');self.assertEqual(r['outcome'],'UNCHANGED')
        self.assertEqual(self.store.read(),other)
    def test_independent_admission_and_completion_receipts(self):
        self.assertEqual(self.a.revoke(),'OK')
        updated=self.store.update(self.old.receipt,{'LATER.TXT':b'later'})
        self.a.admit_override='ignore_stale'
        self.assertEqual(self.a.bind(self.old.receipt),'STALE_GENERATION')
        self.assertEqual(self.a.bind(updated.receipt),'OK')
        t=self.a.fill('B.TXT',b'x');self.a.invalid='plausible_receipt'
        r=self.a.call(COMMIT,txid=t);self.assertEqual(r['outcome'],'UNKNOWN');self.check(r,'VERIFY_MISMATCH')
        self.assertEqual(self.a.calls,1);self.assertEqual(self.a.inspects,1)
        self.assertEqual(self.a.call(COMMIT,txid=t),r);self.check(self.a.call(RELEASE,txid=t),'UNCERTAIN')
        self.assertEqual(self.a.reconcile()['outcome'],'PRIOR_VISIBLE')
        self.assertEqual(self.store.read(),updated)

    def test_commit_observation_failure_is_uncertain(self):
        t=self.a.fill('B.TXT',b'x');self.a.inspect_override='fail'
        r=self.a.call(COMMIT,txid=t);self.assertEqual(r['outcome'],'UNKNOWN');self.check(r,'READ_IO')
        self.assertEqual(self.a.calls,1);self.assertEqual(self.a.inspects,1)
        self.assertEqual(self.a.call(COMMIT,txid=t),r);self.assertEqual(self.a.inspects,1)
        self.assertEqual(self.a.reconcile()['outcome'],'UNKNOWN')
        self.check(self.a.call(RELEASE,txid=t),'UNCERTAIN')
        self.a.inspect_override='bad_outcome';self.assertEqual(self.a.reconcile()['outcome'],'UNKNOWN')
        self.a.inspect_override=None;self.assertEqual(self.a.reconcile()['outcome'],'PROPOSED_VISIBLE')
        self.check(self.a.call(RELEASE,txid=t),'OK')
        self.assertEqual(self.store.read_retained(self.old.receipt),self.old)

    def test_maximum_concurrent_commit(self):
        data=bytes(range(256))*16384;t=self.a.fill('BIG.BIN',data)
        packet=self.a.wire(COMMIT,txid=t)
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=list(pool.map(lambda _:self.a.request(packet),range(2)))
        self.assertEqual(result[0],result[1]);r=decode(result[0]);self.check(r,'OK');self.assertEqual(r['got'],4*1024*1024)
        self.assertEqual(self.a.calls,1)
        self.assertEqual({e.name:e.data for e in parse_image(self.store.read().image).entries}['BIG.BIN'],data)
        self.assertEqual(self.store.read_retained(self.old.receipt),self.old)
    def test_noop_empty_and_failed_noop_observation(self):
        t=self.a.fill('EMPTY.TXT',b'');r=self.a.call(COMMIT,txid=t);self.assertEqual(r['outcome'],'COMMITTED')
        before=self.store.read();self.check(self.a.call(RELEASE,txid=t),'OK');self.assertEqual(self.a.bind(),'OK')
        t=self.a.fill('EMPTY.TXT',b'',True);r=self.a.call(COMMIT,txid=t)
        self.assertEqual((r['outcome'],r['gen'],r['digest'].hex()),('COMMITTED',before.receipt.generation,before.receipt.sha256));self.assertEqual(self.store.read(),before)
        self.check(self.a.call(RELEASE,txid=t),'OK');self.assertEqual(self.a.bind(),'OK')
        t=self.a.fill('EMPTY.TXT',b'',True);self.a.inspect_override='fail';r=self.a.call(COMMIT,txid=t);self.assertEqual(r['outcome'],'UNKNOWN')
        self.a.inspect_override=None;self.assertEqual(self.a.reconcile()['outcome'],'PRIOR_VISIBLE')
        self.assertEqual(self.a.call(COMMIT,txid=t),r);self.check(self.a.call(RELEASE,txid=t),'OK')
        self.assertEqual(self.store.read(),before)
    def test_trusted_catalog_clock_and_expire_boundaries(self):
        self.assertEqual(self.a.revoke(),'OK');self.a.admit_override='duplicate'
        self.assertEqual(self.a.bind(),'INVALID_IMAGE');self.a.admit_override=None
        self.assertEqual(self.a.bind(),'OK');t=self.a.begin('B.TXT',b'a')
        self.assertEqual(CODES[self.l.atlas_fwr_expire(self.a.s,9999)],'OK')
        self.assertEqual(CODES[self.l.atlas_fwr_expire(self.a.s,10000)],'EXPIRED')
        self.a.now=10000;self.check(self.a.call(STATUS,txid=t),'STALE_GRANT')
        self.assertEqual(self.a.bind(),'OK')
        self.a.now=(1<<64)-10000
        self.check(self.a.call(BEGIN,name=b'X.TXT',offset=1,payload=md(b'x')),'CLOCK_FAULT')
        self.assertOld();self.assertEqual(self.a.calls,0)
    def test_alias_exact_capture_and_output_bounds(self):
        t=self.a.begin('B.TXT',b'abc')
        p=self.a.wire(CHUNK,txid=t,payload=b'abc');buf=C.create_string_buffer(p,len(p))
        rc=self.l.atlas_fwr_exchange(self.a.s,C.byref(self.a.ingress),0,buf,len(p),buf,len(p))
        self.assertEqual(rc,0)
        self.check(decode(buf.raw[:RES]),'OK');self.assertEqual(buf.raw[RES:],p[RES:])
        self.assertEqual(self.a.call(STATUS,txid=t)['got'],3)
        self.check(self.a.call(COMMIT,txid=t),'OK');self.assertEqual(self.a.calls,1)
    def test_restart_stale_epoch_and_passive_output_capacity(self):
        t=self.a.begin('B.TXT',b'abc');p=self.a.wire(CHUNK,txid=t,payload=b'abc')
        out=C.create_string_buffer(RES-1)
        self.assertNotEqual(self.l.atlas_fwr_exchange(self.a.s,C.byref(self.a.ingress),0,p,len(p),out,len(out)),0)
        self.assertEqual(self.a.call(STATUS,txid=t)['got'],0)
        self.a.close();self.a=Adapter(self.l,self.store,boot=BOOT+1);self.assertEqual(self.a.bind(),'OK')
        t=self.a.begin('B.TXT',b'abc');self.check(decode(self.a.request(p)),'STALE_GRANT')
        self.assertEqual(self.a.call(STATUS,txid=t)['got'],0);self.assertOld()
if __name__=='__main__':unittest.main(verbosity=2)

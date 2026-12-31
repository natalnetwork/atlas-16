"""DOS2b: actual GenerationStore-backed staging, no raw media."""
import errno, hashlib, subprocess, sys, tempfile, unittest
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
import threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Software/tools'))
from atlasfs import build_image, parse_image
from atlasfs_generation import GenerationStore, IO
from atlasfs_write_service import WriteService, ServiceError, MAX_FILE
def sha(x):return hashlib.sha256(x).hexdigest()
def files(s):return {e.name:e.data for e in parse_image(s.image).entries}
class FaultIO(IO):
    def __init__(self):self.fault=None;self.calls=0;self.replace_before=False;self.unexpected=False
    def event(self,phase,lba=None):
        if phase=='before-commit':self.calls+=1
        if phase==self.fault:raise OSError(errno.EIO,'injected physical I/O error')
        if phase=='pointer-replaced' and self.unexpected:raise RuntimeError('unexpected host failure after rename')
    def replace(self,dfd,source,target):
        if self.replace_before:raise OSError(errno.EIO,'failed before rename, ambiguous completion')
        return super().replace(dfd,source,target)
class Test(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.io=FaultIO();self.root=Path(self.temp.name)/'volume'
        self.store=GenerationStore.initialize(self.root,build_image({'A.TXT':b'original'}),io=self.io)
        self.old=self.store.read();self.now=0
        self.service=WriteService(self.store,clock=lambda:self.now,timeout=10)
        self.grant=self.service.bind(1,self.old.receipt)
    def tearDown(self):self.temp.cleanup()
    def unchanged(self):
        self.assertEqual(self.store.read(),self.old)
        self.assertEqual(self.store.read_retained(self.old.receipt),self.old)
    def code(self,code,func,*args,**kw):
        with self.assertRaises(ServiceError) as e:func(*args,**kw)
        self.assertEqual(e.exception.code,code)
    def stage(self,data=b'new',name='A.TXT',replace=True):
        t=self.service.begin(self.grant,name,len(data),sha(data),replace=replace)
        for i in range(0,len(data),512):self.service.chunk(self.grant,t,i,data[i:i+512])
        return t
    def test_exact_commit_idempotence_and_pinned_mount(self):
        data=bytes(range(256))*5+b'end'
        t=self.service.begin(self.grant,'A.TXT',len(data),sha(data),replace=True)
        for i in range(0,len(data),512):
            chunk=data[i:i+512]
            self.assertEqual(self.service.chunk(self.grant,t,i,chunk),i+len(chunk))
            self.assertEqual(self.service.chunk(self.grant,t,i,chunk),i+len(chunk))
        self.unchanged();n=self.io.calls
        r=self.service.commit(self.grant,t);self.assertEqual(r.outcome,'COMMITTED');self.assertEqual(self.io.calls,n+1)
        self.assertEqual(self.service.commit(self.grant,t),r);self.assertEqual(self.io.calls,n+1)
        self.assertEqual(files(self.store.read())['A.TXT'],data)
        self.assertEqual(self.store.read_retained(self.old.receipt),self.old)
        self.assertEqual(self.grant.receipt,self.old.receipt)
        self.service.release(self.grant,t);self.code('STALE_GRANT',self.service.commit,self.grant,t)
        self.code('STALE_GENERATION',self.service.bind,1,self.old.receipt)
        self.assertEqual(self.service.bind(1,self.store.read().receipt).receipt,self.store.read().receipt)
    def test_invalid_requests_preserve_staging(self):
        self.code('BUSY',self.service.bind,1,self.old.receipt)
        for name in ('../X','/A','a.txt','A/../B','A'*17):
            self.code('BAD_NAME',self.service.begin,self.grant,name,0,sha(b''))
        for size in (-1,MAX_FILE+1,True,'3'):
            self.code('BAD_LENGTH',self.service.begin,self.grant,'A.TXT',size,sha(b''))
        self.code('BAD_DIGEST',self.service.begin,self.grant,'A.TXT',3,'0'*63)
        self.code('EXISTS',self.service.begin,self.grant,'A.TXT',3,sha(b'new'))
        t=self.service.begin(self.grant,'A.TXT',3,sha(b'new'),replace=True)
        self.code('STALE_GRANT',self.service.chunk,object(),t,0,b'new')
        self.code('STALE_TRANSACTION',self.service.chunk,self.grant,t+1,0,b'new')
        self.code('BAD_OFFSET',self.service.chunk,self.grant,t,1,b'n')
        self.code('BAD_CHUNK',self.service.chunk,self.grant,t,0,b'')
        self.code('BAD_CHUNK',self.service.chunk,self.grant,t,0,b'x'*513)
        self.code('INCOMPLETE',self.service.commit,self.grant,t)
        self.assertEqual(self.service.chunk(self.grant,t,0,b'n'),1)
        self.code('BAD_OFFSET',self.service.chunk,self.grant,t,0,b'x')
        self.code('BAD_OFFSET',self.service.chunk,self.grant,t,0,b'ne')
        self.assertEqual(self.service.chunk(self.grant,t,1,b'ew'),3)
        self.code('BAD_OFFSET',self.service.chunk,self.grant,t,0,b'n')
        self.unchanged()
        self.assertEqual(self.service.commit(self.grant,t).outcome,'COMMITTED')
    def test_passive_status_and_expiry_poll(self):
        t=self.service.begin(self.grant,'A.TXT',3,sha(b'new'),replace=True)
        self.service.chunk(self.grant,t,0,b'n')
        n=self.io.calls;status=self.service.status(self.grant,t)
        self.assertEqual((status.received,status.expected,status.state),(1,3,'STAGING'))
        self.assertEqual(self.service.status(self.grant,t),status);self.assertEqual(self.io.calls,n)
        self.now=9;self.assertFalse(self.service.expire_idle());self.now=10
        self.assertTrue(self.service.expire_idle());self.code('STALE_GRANT',self.service.status,self.grant,t)
        self.unchanged()

    def test_digest_mismatch_and_abort(self):
        t=self.service.begin(self.grant,'A.TXT',3,sha(b'new'),replace=True);self.service.chunk(self.grant,t,0,b'bad')
        n=self.io.calls;r=self.service.commit(self.grant,t)
        self.assertEqual((r.outcome,r.code),('UNCHANGED','DIGEST_MISMATCH'))
        self.assertEqual(self.service.commit(self.grant,t),r);self.assertEqual(self.io.calls,n)
        self.service.release(self.grant,t);self.unchanged()
        g=self.service.bind(2,self.old.receipt);t=self.service.begin(g,'B.TXT',0,sha(b''))
        self.assertEqual(self.service.abort(g,t).outcome,'UNCHANGED');self.unchanged()
        self.service.release(g,t)
    def test_empty_create_and_noop(self):
        t=self.stage(b'',name='B.TXT',replace=False);r=self.service.commit(self.grant,t)
        self.assertEqual(r.outcome,'COMMITTED');self.assertEqual(files(self.store.read())['B.TXT'],b'')
        self.service.release(self.grant,t)
        current=self.store.read();g=self.service.bind(2,current.receipt)
        t=self.service.begin(g,'B.TXT',0,sha(b''),replace=True)
        r=self.service.commit(g,t)
        self.assertEqual(r.outcome,'COMMITTED');self.assertEqual(r.generation,current.receipt.generation)
    def test_revocation_and_deadline(self):
        t=self.stage();self.now=11
        self.code('EXPIRED',self.service.commit,self.grant,t);self.unchanged()
        g=self.service.bind(1,self.old.receipt);t=self.service.begin(g,'C.TXT',2,sha(b'hi'))
        self.service.revoke(g);self.code('STALE_GRANT',self.service.chunk,g,t,0,b'hi');self.unchanged()
    def test_actual_c_media_pinned_during_service_commit(self):
        root=Path(__file__).resolve().parents[1];exe=Path(self.temp.name)/'media'
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',
                        str(root/'Tools/test_atlasfs_generation_media.c'),
                        str(root/'Software/tools/atlas_disk_image.c'),'-o',str(exe)],check=True)
        oldpath=self.root/self.old.receipt.image_name
        proc=subprocess.Popen([str(exe),str(oldpath)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            self.assertEqual(proc.stdout.readline(),b'READY\n')
            t=self.stage(bytes(range(256))*3,name='BRIEF.ODT',replace=False)
            result=self.service.commit(self.grant,t);self.assertEqual(result.outcome,'COMMITTED')
            new=self.store.read();newpath=self.root/new.receipt.image_name
            output,err=proc.communicate((str(newpath)+'\n').encode(),timeout=20)
            self.assertEqual(proc.returncode,0,err.decode(errors='replace'))
            self.assertEqual(output,self.old.image+new.image+self.old.image)
            self.assertEqual(self.grant.receipt,self.old.receipt)
        finally:
            if proc.poll() is None:proc.kill();proc.wait()

    def test_external_commit_cas(self):
        t=self.stage();other=self.store.update(self.old.receipt,{'OTHER.TXT':b'changed'})
        r=self.service.commit(self.grant,t);self.assertEqual((r.outcome,r.code),('UNCHANGED','STALE_GENERATION'))
        self.assertEqual(self.store.read(),other);self.assertEqual(self.store.read_retained(self.old.receipt),self.old)
    def test_backend_unchanged_fault(self):
        t=self.stage();self.io.fault='image-synced'
        r=self.service.commit(self.grant,t);self.assertEqual(r.outcome,'UNCHANGED');self.assertEqual(r.phase,'image-synced')
        self.assertEqual(self.service.commit(self.grant,t),r);self.unchanged()
    def test_uncertain_commit_is_not_retry(self):
        t=self.stage();self.io.fault='pointer-replaced';n=self.io.calls
        r=self.service.commit(self.grant,t);self.assertEqual(r.outcome,'UNKNOWN')
        self.assertEqual(self.service.commit(self.grant,t),r);self.assertEqual(self.io.calls,n+1)
        self.assertIn('do not retry',r.message.lower());self.assertIn('A.TXT',r.message)
        self.code('UNCERTAIN',self.service.release,self.grant,t)
        self.code('UNCERTAIN',self.service.bind,2,self.store.read().receipt)
        self.io.fault=None
        rr=self.service.reconcile();self.assertEqual(rr.outcome,'PROPOSED_VISIBLE')
        self.assertEqual(self.io.calls,n+1);self.assertEqual(files(self.store.read())['A.TXT'],b'new')
        self.assertEqual(self.store.read_retained(self.old.receipt),self.old)
        self.service.release(self.grant,t)
    def test_full_max_file_and_concurrent_commit(self):
        data=bytes(range(256))*(MAX_FILE//256);t=self.stage(data,name='LARGE.ODT',replace=False)
        n=self.io.calls;barrier=threading.Barrier(2)
        def run():barrier.wait();return self.service.commit(self.grant,t)
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs=[pool.submit(run) for _ in range(2)];a,b=[f.result(timeout=30) for f in jobs]
        self.assertEqual(a,b);self.assertEqual(a.outcome,'COMMITTED');self.assertEqual(self.io.calls,n+1)
        self.assertEqual(files(self.store.read())['LARGE.ODT'],data)
        self.assertEqual(self.store.read_retained(self.old.receipt),self.old)

    def test_identity_forgery_and_deadline_policy(self):
        fake=replace(self.grant)
        self.assertEqual(fake.receipt,self.grant.receipt)
        self.code('STALE_GRANT',self.service.begin,fake,'A.TXT',3,sha(b'new'),replace=True)
        t=self.service.begin(self.grant,'A.TXT',3,sha(b'new'),replace=True)
        self.now=9;self.service.chunk(self.grant,t,0,b'n')
        self.now=17;self.service.chunk(self.grant,t,0,b'n') # retransmit does not extend
        self.now=19;self.code('EXPIRED',self.service.chunk,self.grant,t,1,b'ew');self.unchanged()

    def test_uncertain_revoked_and_reconciled_prior(self):
        t=self.stage();self.io.replace_before=True
        r=self.service.commit(self.grant,t);self.assertEqual(r.outcome,'UNKNOWN')
        self.service.revoke(self.grant)
        self.code('STALE_GRANT',self.service.commit,self.grant,t)
        self.code('UNCERTAIN',self.service.bind,1,self.old.receipt)
        self.io.replace_before=False
        rr=self.service.reconcile();self.assertEqual(rr.outcome,'PRIOR_VISIBLE')
        self.unchanged();self.assertEqual(self.service.bind(1,self.old.receipt).receipt,self.old.receipt)

    def test_uncertain_other_generation_never_report_success(self):
        t=self.stage();self.io.fault='pointer-replaced'
        r=self.service.commit(self.grant,t);self.assertEqual(r.outcome,'UNKNOWN')
        self.io.fault=None;new=self.store.read()
        other=self.store.update(new.receipt,{'LATER.TXT':b'later'})
        rr=self.service.reconcile();self.assertEqual(rr.outcome,'OTHER_GENERATION')
        self.assertEqual(rr.generation,other.receipt.generation)
        self.assertEqual(self.service.commit(self.grant,t),r)
        self.service.release(self.grant,t)

    def test_unexpected_post_rename_failure_fences(self):
        t=self.stage();self.io.unexpected=True;n=self.io.calls
        r=self.service.commit(self.grant,t);self.assertEqual(r.outcome,'UNKNOWN')
        self.assertEqual(self.service.commit(self.grant,t),r);self.assertEqual(self.io.calls,n+1)
        self.assertIn('do not retry',r.message.lower());self.assertIn('A.TXT',r.message)
        self.code('UNCERTAIN',self.service.release,self.grant,t)
        self.code('MANUAL_RECONCILIATION_REQUIRED',self.service.reconcile)
        self.assertEqual(self.store.read_retained(self.old.receipt),self.old)

    def test_blocked_sector_preserves_diagnostics(self):
        self.service.revoke(self.grant)
        s=GenerationStore(self.root,blocked_write_lbas={2})
        srv=WriteService(s);g=srv.bind(1,self.old.receipt);t=srv.begin(g,'A.TXT',3,sha(b'new'),replace=True);srv.chunk(g,t,0,b'new')
        r=srv.commit(g,t);self.assertEqual((r.outcome,r.code,r.lba),('UNCHANGED','BLOCKED_WRITE',2));self.unchanged()
        self.assertIn('A.TXT',r.message);self.assertIn('LBA 2',r.message);self.assertIn('blocked',r.message.lower())
if __name__=='__main__':unittest.main(verbosity=2)

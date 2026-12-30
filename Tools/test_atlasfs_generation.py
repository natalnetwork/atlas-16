"""Actual regular-image generation and recovery fault fixtures (DOS2a)."""
import errno, os, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Software/tools'))
from atlasfs import build_image, parse_image
from atlasfs_generation import GenerationStore, TransactionError, IO

INITIAL=build_image({'A.TXT':b'original data','B.BIN':bytes(range(256))*2})
UPDATED={'A.TXT':b'new data'+bytes(range(256))*3,'C.TXT':b'addition'}
def files(image):return {e.name:e.data for e in parse_image(image).entries}

class FaultIO(IO):
    def __init__(self):self.actions={};self.counts={}
    def event(self,phase,lba=None):
        k=(phase,lba);self.counts[k]=self.counts.get(k,0)+1
        action=self.actions.get(k)
        if isinstance(action,list):
            if not action:return
            action=action.pop(0)
        if action:action()
    def pwrite(self,fd,data,offset):
        k=('pwrite',offset//512);self.counts[k]=self.counts.get(k,0)+1
        action=self.actions.get(k)
        if isinstance(action,list):action=action.pop(0) if action else None
        if action:return action(fd,data,offset)
        return super().pwrite(fd,data,offset)
    def pread(self,fd,size,offset):
        k=('pread',offset//512);self.counts[k]=self.counts.get(k,0)+1
        action=self.actions.get(k)
        if isinstance(action,list):action=action.pop(0) if action else None
        if action:return action(fd,size,offset)
        return super().pread(fd,size,offset)

def eio(*a):raise OSError(errno.EIO,'injected I/O error')

def child(root,phase):
    class ExitIO(IO):
        def event(self,p,lba=None):
            if p==phase:os._exit(73)
    s=GenerationStore(root,io=ExitIO())
    old=s.read()
    s.update(old.receipt,UPDATED,replace=True)
    raise RuntimeError('interrupt point not reached')

class TestGeneration(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)/'volume'
        self.s=GenerationStore.initialize(self.root,INITIAL)
        self.old=self.s.read()
    def tearDown(self):self.temp.cleanup()
    def assertOld(self):
        old=GenerationStore(self.root).read()
        self.assertEqual(old.receipt,self.old.receipt)
        self.assertEqual(old.image,INITIAL)
        self.assertEqual((self.root/self.old.receipt.image_name).read_bytes(),INITIAL)
    def test_commit_and_reopen(self):
        p=self.s.update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual(p.receipt.generation,1)
        self.assertEqual(files(p.image),{**files(INITIAL),**UPDATED})
        self.assertEqual(GenerationStore(self.root).read(),p)
        self.assertEqual((self.root/self.old.receipt.image_name).read_bytes(),INITIAL)
        self.assertNotEqual(p.receipt.image_name,self.old.receipt.image_name)
        with self.assertRaises(TransactionError) as e:self.s.update(self.old.receipt,{'A.TXT':b'x'},replace=True)
        self.assertEqual(e.exception.kind,'STALE_GENERATION')
        self.assertEqual(e.exception.outcome,'UNCHANGED')
        self.assertEqual(self.s.read(),p)
        self.assertEqual(self.s.update(p.receipt,UPDATED,replace=True),p)
    def test_explicit_replacement_and_blocked_lba(self):
        with self.assertRaises(TransactionError):self.s.update(self.old.receipt,UPDATED)
        self.assertOld()
        io=FaultIO();s=GenerationStore(self.root,io=io,blocked_write_lbas={2})
        with self.assertRaises(TransactionError) as e:s.update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual((e.exception.kind,e.exception.lba,e.exception.outcome),('BLOCKED_WRITE',2,'UNCHANGED'))
        self.assertEqual((e.exception.region,e.exception.affected_file),('data','A.TXT'))
        self.assertFalse(any(k[0]=='pwrite' for k in io.counts))
        self.assertOld()
        io=FaultIO();s=GenerationStore(self.root,io=io,blocked_read_lbas={2})
        with self.assertRaises(TransactionError) as e:s.update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual((e.exception.kind,e.exception.lba,e.exception.outcome),('BLOCKED_READ',2,'UNCHANGED'))
        self.assertEqual((e.exception.region,e.exception.affected_file),('unresolved',None))
        self.assertNotIn(('pread',2),io.counts)
        self.assertFalse(any(k[0]=='pwrite' for k in io.counts))
        self.assertOld()
    def test_retry_and_short_write(self):
        io=FaultIO()
        def partial(fd,data,offset):return os.pwrite(fd,data[:17],offset)
        io.actions[('pwrite',2)]=[eio,partial]
        io.actions[('pread',1)]=[eio]
        s=GenerationStore(self.root,io=io,retries=3)
        p=s.update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual(files(p.image),{**files(INITIAL),**UPDATED})
        self.assertEqual(io.counts[('pwrite',2)],3)
        self.assertEqual((self.root/self.old.receipt.image_name).read_bytes(),INITIAL)
    def test_permanent_error_is_not_permanent_bad_mark(self):
        io=FaultIO();io.actions[('pwrite',2)]=eio
        s=GenerationStore(self.root,io=io,retries=3)
        with self.assertRaises(TransactionError) as e:s.update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual((e.exception.kind,e.exception.lba,e.exception.attempts,e.exception.outcome),('WRITE_IO',2,3,'UNCHANGED'))
        self.assertEqual(io.counts[('pwrite',2)],3)
        self.assertOld()
        p=self.s.update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual(p.receipt.generation,1)
    def test_readback_same_checksum_not_accepted(self):
        io=FaultIO()
        def corrupt():
            stage=next(self.root.glob('.stage-image-*'))
            with stage.open('r+b') as f:
                f.seek(2*512);b=bytearray(f.read(4));a=int.from_bytes(b[:2],'little');z=int.from_bytes(b[2:],'little')
                f.seek(2*512);f.write(((a+1)&65535).to_bytes(2,'little')+((z-1)&65535).to_bytes(2,'little'));f.flush();os.fsync(f.fileno())
        io.actions[('image-synced',None)]=corrupt
        with self.assertRaises(TransactionError) as e:GenerationStore(self.root,io=io).update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual((e.exception.kind,e.exception.lba,e.exception.outcome),('VERIFY_MISMATCH',2,'UNCHANGED'))
        self.assertEqual((e.exception.region,e.exception.affected_file),('data','A.TXT'))
        self.assertOld()
    def test_crash_and_commit_failure_outcomes(self):
        pre=['image-synced','image-verified','generation-linked','generation-dir-synced','pointer-synced','pointer-verified','before-commit']
        for phase in pre:
            with self.subTest(phase=phase):
                io=FaultIO();io.actions[(phase,None)]=eio
                with self.assertRaises(TransactionError) as e:GenerationStore(self.root,io=io).update(self.old.receipt,UPDATED,replace=True)
                self.assertEqual(e.exception.outcome,'UNCHANGED');self.assertOld()
        for phase in ('pointer-replaced','pointer-dir-synced','before-final-read'):
            with self.subTest(phase=phase):
                root=Path(self.temp.name)/phase;s=GenerationStore.initialize(root,INITIAL);o=s.read()
                io=FaultIO();io.actions[(phase,None)]=eio
                with self.assertRaises(TransactionError) as e:GenerationStore(root,io=io).update(o.receipt,UPDATED,replace=True)
                self.assertEqual(e.exception.outcome,'UNKNOWN')
                self.assertEqual(files(GenerationStore(root).read().image),{**files(INITIAL),**UPDATED})
                self.assertEqual((root/o.receipt.image_name).read_bytes(),INITIAL)
    def test_actual_process_exit_and_reopen(self):
        for phase in ('image-synced','generation-linked','generation-dir-synced','pointer-verified','pointer-replaced','pointer-dir-synced'):
            root=Path(self.temp.name)/('exit-'+phase);s=GenerationStore.initialize(root,INITIAL);o=s.read()
            p=subprocess.run([sys.executable,__file__,'--child',str(root),phase],timeout=20)
            self.assertEqual(p.returncode,73,phase)
            got=GenerationStore(root).read()
            self.assertEqual(got.receipt.generation,1 if phase.startswith('pointer-replaced') or phase=='pointer-dir-synced' else 0)
            self.assertEqual(files(got.image),{**files(INITIAL),**UPDATED} if got.receipt.generation else files(INITIAL))
            self.assertEqual((root/o.receipt.image_name).read_bytes(),INITIAL)
    def test_lock_and_symlink(self):
        import fcntl
        with (self.root/'.atlas-lock').open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaises(TransactionError) as e:self.s.update(self.old.receipt,UPDATED,replace=True)
            self.assertEqual(e.exception.kind,'BUSY')
        self.assertOld()
        with (self.root/self.old.receipt.image_name).open('rb') as image:
            fcntl.flock(image,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaises(TransactionError) as e:self.s.read()
            self.assertEqual(e.exception.kind,'IMAGE_LOCKED')
        self.assertOld()
        other=Path(self.temp.name)/'other';other.write_bytes(b'untouched')
        (self.root/'CURRENT').unlink();(self.root/'CURRENT').symlink_to(other)
        with self.assertRaises(TransactionError):self.s.update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual(other.read_bytes(),b'untouched')
    def test_corrupt_marker_or_generation(self):
        cur=self.root/'CURRENT';old=cur.read_bytes()
        cur.write_bytes(old+b' ')
        with self.assertRaises(TransactionError):self.s.read()
        cur.write_bytes(old)
        image=self.root/self.old.receipt.image_name
        b=bytearray(image.read_bytes());b[1024]^=1;image.chmod(0o600);image.write_bytes(b);image.chmod(0o400)
        with self.assertRaises(TransactionError):self.s.read()

    def test_read_exhaustion_and_retry_codes(self):
        for ex,kind,which,attempts in [
            (errno.ETIMEDOUT,'READ_TIMEOUT','pread',3),
            (errno.EIO,'READ_IO','pread',3),
            (errno.EROFS,'WRITE_PROTECTED','pwrite',1),
            (errno.ENOSPC,'NO_SPACE','pwrite',1),
            (errno.ETIMEDOUT,'WRITE_TIMEOUT','pwrite',3),
        ]:
            with self.subTest(errno=ex,operation=which):
                io=FaultIO()
                def fail(*a):raise OSError(ex,'injected error')
                io.actions[(which,2)]=fail
                with self.assertRaises(TransactionError) as e:
                    GenerationStore(self.root,io=io).update(self.old.receipt,UPDATED,replace=True)
                err=e.exception
                self.assertEqual((err.kind,err.lba,err.attempts,err.os_errno,err.outcome),
                                 (kind,2,attempts,ex,'UNCHANGED'))
                self.assertEqual(err.names,('A.TXT','C.TXT'))
                self.assertOld()

    def test_uncertain_replace_and_reconciliation(self):
        for before in (True,False):
            root=Path(self.temp.name)/str(before);s=GenerationStore.initialize(root,INITIAL);o=s.read()
            class FailCommit(IO):
                def replace(self,dfd,source,target):
                    if not before:super().replace(dfd,source,target)
                    eio()
            with self.assertRaises(TransactionError) as e:GenerationStore(root,io=FailCommit()).update(o.receipt,UPDATED,replace=True)
            err=e.exception
            self.assertEqual(err.outcome,'UNKNOWN')
            self.assertEqual(err.prior,o.receipt)
            self.assertEqual(err.proposed.generation,1)
            visible,snap=s.reconcile(err)
            self.assertEqual(visible,'PRIOR_VISIBLE' if before else 'PROPOSED_VISIBLE')
            self.assertEqual(snap.receipt,err.prior if before else err.proposed)
            self.assertEqual((root/o.receipt.image_name).read_bytes(),INITIAL)
            # A later authorized operation may create a different next
            # generation; do not mistake it for this unknown commit.
            p=s.update(snap.receipt,{'A.TXT':b'another'},replace=True)
            self.assertEqual(s.reconcile(err),('OTHER_GENERATION',p))

    def test_actual_sync_error_and_reopen(self):
        class FailSync(IO):
            def sync(self,fd):
                eio()
        with self.assertRaises(TransactionError) as e:GenerationStore(self.root,io=FailSync()).update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual((e.exception.phase,e.exception.outcome),('image-write','UNCHANGED'))
        self.assertOld()
        class FailDirectorySync(IO):
            def __init__(self):self.replaced=False
            def replace(self,*a):
                super().replace(*a);self.replaced=True
            def sync(self,fd):
                if self.replaced:eio()
                super().sync(fd)
        with self.assertRaises(TransactionError) as e:GenerationStore(self.root,io=FailDirectorySync()).update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual(e.exception.outcome,'UNKNOWN')
        self.assertEqual(self.s.reconcile(e.exception)[0],'PROPOSED_VISIBLE')
        self.assertEqual((self.root/self.old.receipt.image_name).read_bytes(),INITIAL)

    def test_input_scope_and_nonregular_generation(self):
        for updates in ({'../BAD':b'x'},{'A.TXT':'not bytes'},['bad'],{},None):
            with self.assertRaises(TransactionError) as e:self.s.update(self.old.receipt,updates,replace=True)
            self.assertEqual(e.exception.kind,'INVALID_REQUEST')
        with self.assertRaises(ValueError):GenerationStore(self.root,blocked_write_lbas={True})
        with self.assertRaises(ValueError):GenerationStore(self.root,blocked_read_lbas={32767})
        with self.assertRaises(ValueError):GenerationStore(self.root,retries=0)
        self.assertOld()
        with self.assertRaises(FileExistsError):GenerationStore.initialize(self.root,INITIAL)
        other=Path(self.temp.name)/'other-file';other.write_bytes(INITIAL)
        target=self.root/self.old.receipt.image_name
        target.unlink();target.symlink_to(other)
        with self.assertRaises(TransactionError):self.s.read()
        self.assertEqual(other.read_bytes(),INITIAL)
        target.unlink();os.mkfifo(target)
        with self.assertRaises(TransactionError):self.s.read()
        self.assertTrue(target.is_fifo())
        # A hardlink is not an immutable exclusively owned generation.
        target.unlink();os.link(other,target)
        with self.assertRaises(TransactionError):self.s.read()
        self.assertEqual(other.read_bytes(),INITIAL)

    def test_precommit_generation_tamper_and_retained_recovery(self):
        io=FaultIO()
        def damage_new():
            new=next(p for p in self.root.glob('GEN-*.IMG') if p.name!=self.old.receipt.image_name)
            new.chmod(0o600)
            with new.open('r+b') as f:
                f.seek(1024);v=f.read(1);f.seek(1024);f.write(bytes([v[0]^1]));f.flush();os.fsync(f.fileno())
            new.chmod(0o400)
        io.actions[('before-commit',None)]=damage_new
        with self.assertRaises(TransactionError) as e:GenerationStore(self.root,io=io).update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual((e.exception.kind,e.exception.phase,e.exception.outcome),
                         ('VERIFY_MISMATCH','generation-precommit-recheck','UNCHANGED'))
        self.assertOld()
        # A corrupt generation exactly at publication produces UNKNOWN,
        # not a false success. Old receipt is independently readable.
        class DamageDuringReplace(IO):
            def replace(self,*a):
                damage_new();super().replace(*a)
        # use fresh directory so the chosen generation is unambiguous
        root=self.root
        for orphan in root.glob('GEN-*.IMG'):
            if orphan.name!=self.old.receipt.image_name:orphan.unlink()
        with self.assertRaises(TransactionError) as e:GenerationStore(root,io=DamageDuringReplace()).update(self.old.receipt,UPDATED,replace=True)
        err=e.exception;self.assertEqual(err.outcome,'UNKNOWN')
        with self.assertRaises(TransactionError) as c:self.s.reconcile(err)
        self.assertEqual(c.exception.outcome,'UNKNOWN')
        self.assertEqual(self.s.read_retained(self.old.receipt),self.old)

    def test_syscall_order_actual_sync_and_readback(self):
        import stat
        trace=[]
        class RecordingIO(IO):
            def _name(self,fd):
                return Path(os.readlink(f'/proc/self/fd/{fd}')).name
            def pwrite(self,fd,data,offset):
                trace.append(('write',self._name(fd),offset,len(data)))
                return super().pwrite(fd,data,offset)
            def pread(self,fd,size,offset):
                trace.append(('read',self._name(fd),offset,size))
                return super().pread(fd,size,offset)
            def sync(self,fd):
                trace.append(('sync','dir' if stat.S_ISDIR(os.fstat(fd).st_mode) else self._name(fd)))
                super().sync(fd)
            def replace(self,*a):
                trace.append(('replace',));super().replace(*a)
        p=GenerationStore(self.root,io=RecordingIO()).update(self.old.receipt,UPDATED,replace=True)
        idx=trace.index(('replace',))
        stage=next(t[1] for t in trace if t[0]=='write' and t[1].startswith('.stage-image-'))
        pointer=next(t[1] for t in trace if t[0]=='write' and t[1].startswith('.stage-current-'))
        image_sync=trace.index(('sync',stage));pointer_sync=trace.index(('sync',pointer))
        writes=[t for t in trace[:image_sync] if t[0]=='write' and t[1]==stage]
        self.assertEqual([t[2] for t in writes],list(range(0,len(p.image),512)))
        self.assertTrue(all(t[3]==512 for t in writes))
        stage_reads=[i for i,t in enumerate(trace) if t[0]=='read' and t[1]==stage]
        self.assertEqual(len(stage_reads),p.receipt.sectors)
        dir_sync=trace.index(('sync','dir'))
        self.assertTrue(image_sync<min(stage_reads)<=max(stage_reads)<dir_sync<pointer_sync<idx)
        self.assertTrue(any(t[0]=='read' and t[1]==pointer for t in trace[pointer_sync+1:idx]))
        self.assertTrue(any(t[0]=='read' and t[1]==p.receipt.image_name for t in trace[pointer_sync+1:idx]))
        self.assertEqual(trace[idx+1],('sync','dir'))
        self.assertTrue(any(t[0]=='read' and t[1]=='CURRENT' for t in trace[idx+2:]))
        self.assertEqual(self.s.read(),p)

    def test_short_read_retry_and_noop(self):
        io=FaultIO()
        def short(fd,size,offset):return os.pread(fd,7,offset)
        io.actions[('pread',2)]=[short]
        p=GenerationStore(self.root,io=io).update(self.old.receipt,{'A.TXT':files(INITIAL)['A.TXT']},replace=True)
        self.assertEqual(p,self.old)
        self.assertEqual(io.counts[('pread',2)],2)
        self.assertFalse(any(k[0]=='pwrite' for k in io.counts))
        self.assertOld()

    def test_directory_entry_boundary_and_size_limit(self):
        image=build_image({f'F{i:03}.BIN':b'' for i in range(255)})
        root=Path(self.temp.name)/'full-dir';s=GenerationStore.initialize(root,image);old=s.read()
        p=s.update(old.receipt,{'Z.TXT':b'a'})
        self.assertEqual(len(files(p.image)),256)
        self.assertEqual(files(p.image)['Z.TXT'],b'a')
        with self.assertRaises(TransactionError):s.update(p.receipt,{'ZZ.TXT':b'z'})
        self.assertEqual(s.read(),p)
        self.assertEqual(s.read_retained(old.receipt),old)

    def test_existing_c_media_pinned_generation(self):
        """Actual production read-only C layer holds old image across commit."""
        root=Path(__file__).resolve().parents[1]
        exe=Path(self.temp.name)/'pinned-media'
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',
                        str(root/'Tools/test_atlasfs_generation_media.c'),
                        str(root/'Software/tools/atlas_disk_image.c'),'-o',str(exe)],check=True)
        oldpath=self.root/self.old.receipt.image_name
        self.assertEqual(oldpath.stat().st_mode&0o777,0o400)
        proc=subprocess.Popen([str(exe),str(oldpath)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            self.assertEqual(proc.stdout.readline(),b'READY\n')
            p=self.s.update(self.old.receipt,UPDATED,replace=True)
            newpath=self.root/p.receipt.image_name
            self.assertEqual(newpath.stat().st_mode&0o777,0o400)
            output,err=proc.communicate((str(newpath)+'\n').encode(),timeout=20)
            self.assertEqual(proc.returncode,0,err.decode(errors='replace'))
            self.assertEqual(output,INITIAL+p.image+INITIAL)
            self.assertEqual(self.s.read(),p)
        finally:
            if proc.poll() is None:proc.kill();proc.wait()

    def test_stage_read_error_is_precommit(self):
        io=FaultIO()
        def fail_stage():
            io.actions[('pread',2)]=eio
        io.actions[('image-synced',None)]=fail_stage
        with self.assertRaises(TransactionError) as e:
            GenerationStore(self.root,io=io).update(self.old.receipt,UPDATED,replace=True)
        self.assertEqual((e.exception.kind,e.exception.phase,e.exception.lba,e.exception.attempts,e.exception.outcome),
                         ('READ_IO','image-readback',2,3,'UNCHANGED'))
        self.assertOld()

    def test_maximum_volume_and_capacity_failure(self):
        from atlasfs import MAX_SECTORS
        raw=bytes((MAX_SECTORS-2)*512)
        image=build_image({'MAX.BIN':raw})
        self.assertEqual(len(image),MAX_SECTORS*512)
        root=Path(self.temp.name)/'max-volume'
        s=GenerationStore.initialize(root,image);old=s.read()
        # Last sector remains allocated but contains the odd-sized exact
        # payload tail; compare entire 16 MiB generation after commit.
        changed=raw[:-1]
        p=s.update(old.receipt,{'MAX.BIN':changed},replace=True)
        self.assertEqual(p.receipt.sectors,MAX_SECTORS)
        self.assertEqual(files(p.image)['MAX.BIN'],changed)
        self.assertEqual(s.read_retained(old.receipt),old)
        with self.assertRaises(TransactionError) as e:s.update(p.receipt,{'MORE.TXT':b'a'})
        self.assertEqual(e.exception.outcome,'UNCHANGED')
        self.assertEqual(s.read(),p)

    def test_cli_regular_image_edit_and_rejection(self):
        import json
        root=Path(__file__).resolve().parents[1]
        script=root/'Software/tools/atlasfs_generation.py'
        store=Path(self.temp.name)/'cli'
        inp=Path(self.temp.name)/'initial.img';inp.write_bytes(INITIAL)
        new=Path(self.temp.name)/'new.txt';new.write_bytes(b'Atlas!')
        def run(*a):return subprocess.run([sys.executable,str(script),*map(str,a)],capture_output=True,text=True,timeout=20)
        p=run('init',store,inp);self.assertEqual(p.returncode,0,p.stderr);old=json.loads(p.stdout)
        self.assertEqual(json.loads(run('inspect',store).stdout),old)
        self.assertEqual(run('init',store,inp).returncode,2)
        p=run('put',store,'--expect',old['expect'],'--replace','A.TXT='+str(new))
        self.assertEqual(p.returncode,0,p.stderr);fresh=json.loads(p.stdout);self.assertEqual(fresh['generation'],1)
        self.assertEqual(json.loads(run('inspect-retained',store,old['expect']).stdout),old)
        self.assertEqual((store/old['image_name']).read_bytes(),INITIAL)
        p=run('put',store,'--expect',old['expect'],'--replace','A.TXT='+str(new))
        self.assertEqual(p.returncode,2);self.assertEqual(json.loads(p.stderr)['error'],'STALE_GENERATION')
        p=run('put',store,'--expect',fresh['expect'],'Z=/dev/zero')
        self.assertEqual(p.returncode,2)
        self.assertEqual(json.loads(run('inspect',store).stdout),fresh)
        p=run('put',store,'--expect','garbage','A.TXT='+str(new));self.assertEqual(p.returncode,2)
        self.assertEqual(inp.read_bytes(),INITIAL)

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--child':child(Path(sys.argv[2]),sys.argv[3])
    elif len(sys.argv)>1 and sys.argv[1]=='--report':
        import json
        class LedgerResult(unittest.TextTestResult):
            def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.passed=[]
            def addSuccess(self,test):super().addSuccess(test);self.passed.append(test._testMethodName)
        result=unittest.TextTestRunner(verbosity=2,resultclass=LedgerResult).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestGeneration))
        assert result.wasSuccessful()
        value=dict(schema='atlasfs-generation-v1',measurement='actual Linux regular-file operations with controlled fault injection, no physical power-loss timing',groups=result.testsRun,passed=result.passed)
        Path(sys.argv[2]).write_text(json.dumps(value,indent=2)+'\n')
    else:unittest.main(verbosity=2)

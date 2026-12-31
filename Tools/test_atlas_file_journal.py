"""Actual POSIX durable epoch/intent candidate, independent binary oracle.
Only synthetic temporary dirs and regular images. Process exits test
software crash boundaries, not SD controller or power-loss durability.
"""
import ctypes as C,dataclasses,hashlib,os,struct,subprocess,sys,tempfile,unittest
from pathlib import Path
from test_atlas_file_rpc import ROOT,Rcp,Ingress,rcp,pyr,Receipt,GenerationStore,build_image,md
SIZE=440; MARKER='EPOCH.AEJ';LOCK='EPOCH.LCK';TMP='.epoch.tmp'
CLEAR,PENDING,RESOLVED=range(3)
NONE,PRIOR,PROPOSED,OTHER=range(4)
OK,INVALID,BUSY,IO,CORRUPT,EXHAUSTED,FENCE,STALE,MANUAL=range(9)
NEW,OPEN=1,0
HOOK=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint,C.c_uint)
class State(C.Structure):
 _fields_=[('boot',C.c_uint64),('serial',C.c_uint64),('origin_boot',C.c_uint64),('lease',C.c_uint64),('owner',C.c_uint16),('phase',C.c_uint8),('outcome',C.c_uint8),('replace',C.c_uint8),('length',C.c_uint32),('name',C.c_char*17),('digest',C.c_uint8*32),('prior',Rcp),('proposed',Rcp),('observed',Rcp)]
def build(out,source=None,flags=()):
 subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared',*flags,'-I'+str(ROOT/'Software/tools'),str(source or ROOT/'Software/tools/atlas_file_journal.c'),'-lcrypto','-o',str(out)],check=True)
def load(p):
 l=C.CDLL(str(p));j=C.c_void_p
 l.atlas_journal_open.argtypes=[C.c_char_p,C.c_int,HOOK,C.c_void_p,C.POINTER(j)];l.atlas_journal_open.restype=C.c_int
 l.atlas_journal_close.argtypes=[j];l.atlas_journal_close.restype=None
 l.atlas_journal_state.argtypes=[j,C.POINTER(State)];l.atlas_journal_state.restype=C.c_int
 l.atlas_journal_begin.argtypes=[j,C.POINTER(Ingress),C.POINTER(Rcp),C.c_char_p,C.c_int,C.c_uint32,C.c_void_p,C.POINTER(C.c_uint64)];l.atlas_journal_begin.restype=C.c_int
 l.atlas_journal_note.argtypes=[j,C.c_uint64,C.POINTER(Rcp)];l.atlas_journal_note.restype=C.c_int
 l.atlas_journal_reconcile.argtypes=[j,C.c_uint64,C.POINTER(Rcp),C.POINTER(C.c_uint8)];l.atlas_journal_reconcile.restype=C.c_int
 l.atlas_journal_release.argtypes=[j,C.c_uint64,C.POINTER(Rcp),C.c_int];l.atlas_journal_release.restype=C.c_int
 return l
def fake(g=0,s=2,variant='a'):
 return Receipt(g,f'GEN-{g:016X}-'+variant*32+'.IMG',s,hashlib.sha256(bytes([g%256])+variant.encode()).hexdigest())
def decode(raw):
 assert len(raw)==SIZE and hashlib.sha256(raw[:408]).digest()==raw[408:]
 assert raw[:5]==b'AEJ1\x01' and not any(raw[42:44]+raw[402:408])
 def rec(offset):
  g,s,n,d=struct.unpack_from('<QI58s32s',raw,offset)
  return None if not any(raw[offset:offset+102]) else Receipt(g,n.rstrip(b'\0').decode(),s,d.hex())
 boot,serial,origin,lease,owner=struct.unpack_from('<QQQQH',raw,8)
 return dict(boot=boot,serial=serial,origin=origin,lease=lease,owner=owner,phase=raw[5],outcome=raw[6],replace=raw[7],length=struct.unpack_from('<I',raw,44)[0],digest=raw[48:80],name=raw[80:96].rstrip(b'\0'),prior=rec(96),proposed=rec(198),observed=rec(300))
def edit_marker(root,offset,value,fix=True):
 p=root/MARKER;b=bytearray(p.read_bytes());b[offset:offset+len(value)]=value
 if fix:b[408:]=hashlib.sha256(b[:408]).digest()
 p.write_bytes(b)
def open_j(l,root,create=0,hook=None):
 h=C.c_void_p();cb=HOOK() if hook is None else HOOK(hook)
 n=l.atlas_journal_open(os.fsencode(root),create,cb,None,C.byref(h))
 return n,h,cb
class J:
 def __init__(self,l,root,create=0,hook=None):
  self.l=l;self.root=root;self.code,self.h,self.cb=open_j(l,root,create,hook)
 def close(self):
  if self.h:self.l.atlas_journal_close(self.h);self.h=C.c_void_p()
 def state(self):
  s=State();c=self.l.atlas_journal_state(self.h,C.byref(s));return c,s
 def snapshot(self):
  c,s=self.state();assert c==OK,c
  d=decode((self.root/MARKER).read_bytes())
  assert (s.boot,s.serial,s.phase,s.outcome)==(d['boot'],d['serial'],d['phase'],d['outcome'])
  return d
 def begin(self,prior=None,*,boot=None,lease=1,owner=1,name=b'A.TXT',data=b'hello',replace=0):
  if prior is None:prior=fake()
  if boot is None:boot=self.snapshot()['boot']
  serial=C.c_uint64(999)
  c=self.l.atlas_journal_begin(self.h,C.byref(Ingress(boot,lease,owner)),C.byref(rcp(prior)),name,replace,len(data),md(data),C.byref(serial))
  return c,serial.value
 def note(self,serial,r):return self.l.atlas_journal_note(self.h,serial,C.byref(rcp(r)))
 def reconcile(self,serial,r):
  observed=C.c_uint8(99);c=self.l.atlas_journal_reconcile(self.h,serial,C.byref(rcp(r)),C.byref(observed));return c,observed.value
 def release(self,serial,r,drained=1):return self.l.atlas_journal_release(self.h,serial,C.byref(rcp(r)),drained)
 def __enter__(self):assert self.code==OK,self.code;return self
 def __exit__(self,*_):self.close()
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.t=tempfile.TemporaryDirectory();cls.lib=Path(cls.t.name)/'journal.so';build(cls.lib,os.environ.get('ATLAS_JOURNAL_SOURCE'));cls.l=load(cls.lib)
 @classmethod
 def tearDownClass(cls):cls.t.cleanup()
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name)/'j';self.root.mkdir(mode=0o700)
 def tearDown(self):self.t.cleanup()
 def init(self):return J(self.l,self.root,NEW)
 def reopen(self,hook=None):return J(self.l,self.root,OPEN,hook)
 def test_boot_exclusive_and_no_reinitialize(self):
  with self.init() as j:
   self.assertEqual(j.snapshot()['boot'],1)
   self.assertEqual(open_j(self.l,self.root,OPEN)[0],BUSY)
   self.assertNotEqual(open_j(self.l,self.root,NEW)[0],OK)
  for n in range(2,7):
   with self.reopen() as j:self.assertEqual(j.snapshot()['boot'],n)
  self.assertEqual(decode((self.root/MARKER).read_bytes())['serial'],0)
 def test_durable_prepared_prior_recovery(self):
  with self.init() as j:
   self.assertEqual(j.begin(),(OK,1));d=j.snapshot()
   self.assertEqual((d['phase'],d['origin'],d['lease'],d['owner'],d['name'],d['digest'],d['length']),(PENDING,1,1,1,b'A.TXT',md(b'hello'),5))
   self.assertEqual(j.begin(),(FENCE,0));self.assertEqual(j.release(1,fake()),FENCE)
  with self.reopen() as j:
   d=j.snapshot();self.assertEqual((d['boot'],d['origin'],d['serial'],d['prior']),(2,1,1,fake()))
   self.assertEqual(j.begin(),(FENCE,0))
   self.assertEqual(j.reconcile(1,fake(1)),(MANUAL,OTHER))
   self.assertEqual(j.snapshot()['phase'],PENDING)
   self.assertEqual(j.reconcile(1,fake()),(OK,PRIOR))
   self.assertEqual(j.release(1,fake(),0),FENCE)
   self.assertEqual(j.release(1,fake(1)),MANUAL)
   self.assertEqual(j.release(1,fake()),OK)
   self.assertEqual(j.snapshot()['phase'],CLEAR)
   self.assertEqual(j.begin(boot=1),(STALE,0))
   self.assertEqual(j.begin(boot=2),(OK,2))
 def test_actual_generation_proposed_and_exact_receipt(self):
  store=GenerationStore.initialize(Path(self.t.name)/'store',build_image({'A.TXT':b'a'}));old=store.read()
  with self.init() as j:
   c,serial=j.begin(old.receipt,name=b'B.TXT',data=b'xyz');self.assertEqual((c,serial),(OK,1))
   new=store.update(old.receipt,{'B.TXT':b'xyz'});self.assertEqual(j.note(serial,new.receipt),OK)
   self.assertEqual(j.note(serial,new.receipt),OK)
   self.assertEqual(j.note(serial,dataclasses.replace(new.receipt,sha256='f'*64)),STALE)
  with self.reopen() as j:
   self.assertEqual(j.reconcile(1,dataclasses.replace(new.receipt,sha256='f'*64)),(MANUAL,OTHER))
   self.assertEqual(j.reconcile(1,store.read().receipt),(OK,PROPOSED))
   self.assertEqual(j.snapshot()['observed'],new.receipt)
   self.assertEqual(j.release(1,old.receipt),MANUAL)
   self.assertEqual(j.release(1,new.receipt),OK)
  self.assertEqual(store.read_retained(old.receipt),old)
 def test_invalid_and_stale_fields(self):
  with self.init() as j:
   for kw in [dict(boot=0),dict(boot=2),dict(lease=0),dict(owner=0),dict(name=b'../A'),dict(name=b'a.txt'),dict(name=b'A'*17),dict(replace=2),dict(prior=dataclasses.replace(fake(),sectors=1))]:
    self.assertNotEqual(j.begin(**kw)[0],OK)
   self.assertEqual(j.snapshot()['phase'],CLEAR);self.assertEqual(j.begin(),(OK,1))
   self.assertEqual(j.note(2,fake(1)),STALE)
   self.assertEqual(j.note(1,fake(2)),INVALID)
   self.assertEqual(j.reconcile(2,fake()),(STALE,NONE))
   self.assertEqual(j.release(2,fake()),STALE)
 def test_exact_resolved_after_restart(self):
  with self.init() as j:
   self.assertEqual(j.begin(),(OK,1));self.assertEqual(j.note(1,fake(1)),OK)
   self.assertEqual(j.reconcile(1,fake(1)),(OK,PROPOSED))
  with self.reopen() as j:
   self.assertEqual(j.snapshot()['phase'],RESOLVED)
   self.assertEqual(j.reconcile(1,fake()),(MANUAL,OTHER))
   self.assertEqual(j.release(1,fake()),MANUAL)
   self.assertEqual(j.release(1,fake(1)),OK)
  with self.reopen() as j:self.assertEqual((j.snapshot()['boot'],j.snapshot()['serial']),(3,1))
 def test_missing_corrupt_and_bad_directory(self):
  self.assertNotEqual(open_j(self.l,self.root,OPEN)[0],OK)
  with self.init():pass
  p=self.root/MARKER;original=p.read_bytes()
  for offset,value,fix in [(0,b'X',True),(4,b'\x02',True),(5,b'\xff',True),(42,b'\x01',True),(8,b'\0'*8,True),(80,b'X',True),(402,b'\x01',True),(408,b'\xff',False)]:
   p.write_bytes(original);edit_marker(self.root,offset,value,fix)
   self.assertNotEqual(open_j(self.l,self.root,OPEN)[0],OK,(offset,fix))
  p.write_bytes(original);p.unlink();self.assertNotEqual(open_j(self.l,self.root,OPEN)[0],OK);self.assertNotEqual(open_j(self.l,self.root,NEW)[0],OK)
 def test_symlink_hardlink_and_nonregular(self):
  with self.init():pass
  p=self.root/MARKER;raw=p.read_bytes();p.unlink();other=Path(self.t.name)/'other';other.write_bytes(raw)
  p.symlink_to(other);self.assertNotEqual(open_j(self.l,self.root,OPEN)[0],OK);self.assertEqual(other.read_bytes(),raw)
  p.unlink();os.link(other,p);self.assertNotEqual(open_j(self.l,self.root,OPEN)[0],OK);p.unlink()
  os.mkfifo(p,0o600);self.assertNotEqual(open_j(self.l,self.root,OPEN)[0],OK);p.unlink();p.write_bytes(raw);p.chmod(0o600)
  (self.root/TMP).symlink_to(other);self.assertNotEqual(open_j(self.l,self.root,OPEN)[0],OK);self.assertEqual(other.read_bytes(),raw)
 def test_nonempty_and_initialization_interrupt(self):
  root=Path(self.t.name)/'foreign';root.mkdir(mode=0o700);p=root/'untouched';p.write_bytes(b'data')
  self.assertNotEqual(open_j(self.l,root,NEW)[0],OK);self.assertEqual(p.read_bytes(),b'data');self.assertEqual(list(root.iterdir()),[p])
  # An interrupted first initialization is deliberately NOT repaired
  # by silently creating a new epoch in the same directory.
  for step in (1,5,6,7):
   root=Path(self.t.name)/f'initial{step}';root.mkdir(mode=0o700)
   proc=subprocess.run([sys.executable,__file__,'--child-init',str(self.lib),str(root),'1',str(step)],timeout=10)
   self.assertEqual(proc.returncode,77);self.assertNotEqual(open_j(self.l,root,NEW)[0],OK)
   if step<6:self.assertNotEqual(open_j(self.l,root,OPEN)[0],OK)
   else:
    with J(self.l,root,OPEN) as j:self.assertEqual(j.snapshot()['boot'],2)
 def test_monotonic_exhaustion(self):
  with self.init():pass
  edit_marker(self.root,8,struct.pack('<Q',2**64-2))
  with self.reopen() as j:self.assertEqual(j.snapshot()['boot'],2**64-1)
  self.assertEqual(open_j(self.l,self.root,OPEN)[0],EXHAUSTED)
 def test_serial_exhaustion(self):
  with self.init():pass
  edit_marker(self.root,16,struct.pack('<Q',2**64-2))
  with self.reopen() as j:
   self.assertEqual(j.begin(),(OK,2**64-1));self.assertEqual(j.reconcile(2**64-1,fake()),(OK,PRIOR));self.assertEqual(j.release(2**64-1,fake()),OK);self.assertEqual(j.begin(),(EXHAUSTED,0))
 def test_io_failure_poison_and_no_replay(self):
  for step in range(1,8):
   root=Path(self.t.name)/f'fault{step}';root.mkdir(mode=0o700)
   with J(self.l,root,NEW):pass
   def hook(_,op,phase):return int(op==2 and phase==step)
   with J(self.l,root,OPEN,hook) as j:
    self.assertEqual(j.begin()[0],IO);self.assertEqual(j.state()[0],FENCE)
    self.assertEqual(j.begin(boot=2)[0],FENCE)
   with J(self.l,root) as j:
    d=j.snapshot();self.assertIn(d['phase'],(CLEAR,PENDING))
    if d['phase']==PENDING:self.assertEqual(j.reconcile(d['serial'],fake()),(OK,PRIOR))
 def test_process_crash_boundaries(self):
  # Each child uses actual journal operations with kill after exact
  # checkpoints. Old/new complete marker only; no partial publish.
  for op in [1,2,3,4,5]:
   for step in range(1,8):
    root=Path(self.t.name)/f'crash{op}-{step}';root.mkdir(mode=0o700)
    with J(self.l,root,NEW) as j:
     if op>=3:self.assertEqual(j.begin(),(OK,1))
     if op>=4:self.assertEqual(j.note(1,fake(1)),OK)
     if op>=5:self.assertEqual(j.reconcile(1,fake(1)),(OK,PROPOSED))
    proc=subprocess.run([sys.executable,__file__,'--child',str(self.lib),str(root),str(op),str(step)],timeout=10)
    self.assertEqual(proc.returncode,77,(op,step,proc.returncode))
    with J(self.l,root) as j:
     d=j.snapshot();self.assertIn(d['phase'],(CLEAR,PENDING,RESOLVED))
     # Before commit marker replace the prior record survives; after
     # replacement the new record is wholly valid. Never partial.
     # Process exit, not simulated power loss: rename visibility
     # is exact in this local filesystem. Directory-fsync persistence
     # across hardware power loss is a separate physical qualification.
     if op==1:self.assertEqual((d['phase'],d['boot']),(CLEAR,2 if step<6 else 3))
     else:self.assertEqual(d['boot'],3)
     if op==2:self.assertEqual((d['phase'],d['serial']),(CLEAR,0) if step<6 else (PENDING,1))
     if op==3:self.assertEqual(d['phase'],PENDING);self.assertEqual(d['proposed'],None if step<6 else fake(1))
     if op==4:self.assertEqual(d['phase'],PENDING if step<6 else RESOLVED);self.assertEqual(d['observed'],None if step<6 else fake(1))
     if op==5:self.assertEqual(d['phase'],RESOLVED if step<6 else CLEAR)
     self.assertFalse((root/TMP).exists())
def child(lib,root,op,step,create=OPEN):
 l=load(lib)
 def hook(_,o,p):
  if o==op and p==step:os._exit(77)
  return 0
 with J(l,Path(root),create,hook) as j:
  if op==2:j.begin()
  elif op==3:j.note(1,fake(1))
  elif op==4:j.reconcile(1,fake(1))
  elif op==5:j.release(1,fake(1))
 raise SystemExit(4)
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1] in ('--child','--child-init'):child(sys.argv[2],sys.argv[3],int(sys.argv[4]),int(sys.argv[5]),NEW if sys.argv[1]=='--child-init' else OPEN)
 else:unittest.main(verbosity=2)

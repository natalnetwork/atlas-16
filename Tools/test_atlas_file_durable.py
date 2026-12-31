"""Actual C RPC + durable epoch + pre-pointer proposal sink on POSIX test store.
The GenerationStore callback is Python (test only); this is not a target daemon.
"""
import ctypes as C,dataclasses,errno,hashlib,os,stat,subprocess,sys,tempfile,unittest
from pathlib import Path
from test_atlas_file_rpc import ROOT,Rcp,Ingress,Catalog,Result,Admit,Inspect,rcp,pyr,req,decode,md,CODE,CODES,OUT,PHASE,BEGIN,CHUNK,STATUS,COMMIT,RELEASE,ABORT,GenerationStore,build_image,parse_image,TransactionError
from test_atlas_file_journal import J,load as load_j,OK,INVALID,BUSY,IO,CORRUPT,EXHAUSTED,FENCE,STALE,MANUAL,CLEAR,PENDING,RESOLVED,NONE,PRIOR,PROPOSED,OTHER,NEW,OPEN
from atlasfs_generation import IO as StoreIO,_parse_marker
Propose=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(Rcp))
Save=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(Rcp),C.c_char_p,C.c_int,C.POINTER(C.c_uint8),C.c_uint32,Propose,C.c_void_p,C.POINTER(Result))
class Backend(C.Structure):
 _fields_=[('context',C.c_void_p),('admit',Admit),('save',Save),('inspect',Inspect)]
def build(out,source=None,flags=()):
 p=ROOT/'Software/tools'
 subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-pthread',*flags,'-I'+str(p),os.environ.get('ATLAS_JOURNAL_SOURCE',str(p/'atlas_file_journal.c')),str(p/'atlas_file_rpc.c'),str(source or p/'atlas_file_durable.c'),'-lcrypto','-o',str(out)],check=True)
def load(p):
 l=load_j(p);j=C.c_void_p
 l.atlas_durable_create.argtypes=[j,C.POINTER(Backend),C.c_uint32];l.atlas_durable_create.restype=j
 l.atlas_durable_destroy.argtypes=[j];l.atlas_durable_destroy.restype=None
 l.atlas_durable_bind.argtypes=[j,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint64,C.POINTER(C.c_uint32)];l.atlas_durable_bind.restype=C.c_uint16
 l.atlas_durable_exchange.argtypes=[j,C.POINTER(Ingress),C.c_uint64,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t];l.atlas_durable_exchange.restype=C.c_int
 l.atlas_durable_revoke.argtypes=[j,C.POINTER(Ingress)];l.atlas_durable_revoke.restype=C.c_int
 l.atlas_durable_recover.argtypes=[j,C.POINTER(C.c_uint8),C.POINTER(Rcp)];l.atlas_durable_recover.restype=C.c_int
 l.atlas_durable_finish.argtypes=[j,C.POINTER(Ingress),C.c_int];l.atlas_durable_finish.restype=C.c_int
 l.atlas_durable_restart_required.argtypes=[j];l.atlas_durable_restart_required.restype=C.c_int
 return l
class JournalIO(StoreIO):
 def __init__(self):
  self.sink=None;self.sink_ctx=None;self.crash=None;self.error=None;self.skip=False;self.wrong=False;self.notes=0;self.replaces=0
 def replace(self,dfd,source,target):
  # GenerationStore reached its exact sole publication point, after
  # prior, proposed image and staged pointer verification. Record the
  # actual canonical newly staged pointer before calling os.replace.
  if self.sink and not self.skip:
   fd=os.open(source,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=dfd)
   try:
    info=os.fstat(fd);assert stat.S_ISREG(info.st_mode) and info.st_size<=4096
    r=_parse_marker(os.read(fd,4096))
   finally:os.close(fd)
   self.notes+=1
   if self.wrong:r=dataclasses.replace(r,generation=r.generation+1)
   if self.sink(self.sink_ctx,C.byref(rcp(r)))!=OK:raise OSError(errno.EIO,'durable proposal refused')
  if self.crash=='before-pointer':os._exit(81)
  if self.error=='before-pointer':raise OSError(errno.EIO,'injected pre-replace failure')
  self.replaces+=1
  super().replace(dfd,source,target)
  if self.crash=='after-pointer':os._exit(81)
  if self.error=='after-pointer':raise OSError(errno.EIO,'injected post-replace failure')
 def event(self,phase,lba=None):
  if self.crash==phase:os._exit(81)
  if self.error==phase:raise OSError(errno.EIO,'injected phase failure')
class Adapter:
 def __init__(self,l,j,store,io):
  self.l=l;self.j=j;self.store=store;self.io=io;self.ingress=Ingress(j.snapshot()['boot'],1,1);self.epoch=0;self.now=0
  self.saves=0;self.admits=0;self.inspects=0;self.inspect_fault=False;self.override_proposed=False;self.fail_before_callback=False
  @Admit
  def admit(_,prior,out):
   self.admits+=1
   try:
    snap=store.read()
    if pyr(prior.contents)!=snap.receipt:return CODE['STALE_GENERATION']
    entries=parse_image(snap.image).entries;out.contents.count=len(entries);out.contents.observed=rcp(snap.receipt)
    for i,e in enumerate(entries):out.contents.names[i].value=e.name.encode()
    return 0
   except TransactionError as e:return CODE.get(e.kind,CODE['BACKEND_FAILURE'])
  @Save
  def save(_,prior,name,replace,data,length,sink,sink_ctx,out):
   self.saves+=1;r=out.contents;io.sink=sink;io.sink_ctx=sink_ctx
   try:
    if self.fail_before_callback:return -1
    snap=store.update(pyr(prior.contents),{name.decode():C.string_at(data,length)},replace=bool(replace))
    r.code=0;r.outcome=OUT['COMMITTED'];r.lba=0xffffffff;r.receipt=rcp(snap.receipt)
    if self.override_proposed:r.receipt.digest[0]^=1
    return 0
   except TransactionError as e:
    r.code=CODE.get(e.kind,CODE['BACKEND_FAILURE']);r.outcome=OUT[e.outcome];r.phase=PHASE.get(e.phase,0)
    r.lba=0xffffffff if e.lba is None else e.lba;r.attempts=e.attempts;r.os_errno=e.os_errno or 0
    if e.affected_file:r.affected=e.affected_file.encode()
    if e.proposed:r.receipt=rcp(e.proposed)
    return 0
   except Exception:return -1
   finally:io.sink=None;io.sink_ctx=None
  @Inspect
  def inspect(_,out):
   self.inspects+=1;out.contents.code=0;out.contents.outcome=OUT["NONE"];out.contents.lba=0xffffffff
   if self.inspect_fault:return -1
   try:out.contents.receipt=rcp(store.read().receipt);return 0
   except TransactionError:return -1
  self.callbacks=(admit,save,inspect);self.backend=Backend(None,*self.callbacks)
  self.s=l.atlas_durable_create(j.h,C.byref(self.backend),10000);assert self.s
 def close(self):
  if self.s:self.l.atlas_durable_destroy(self.s);self.s=None
 def __enter__(self):return self
 def __exit__(self,*_):self.close()
 def bind(self,prior=None,*,lease=None,boot=None,owner=None):
  if lease is not None:self.ingress.lease=lease
  if boot is not None:self.ingress.boot=boot
  if owner is not None:self.ingress.owner=owner
  epoch=C.c_uint32(0)
  code=self.l.atlas_durable_bind(self.s,C.byref(self.ingress),C.byref(rcp(prior or self.store.read().receipt)),self.now,C.byref(epoch))
  if code==0:self.epoch=epoch.value
  return CODES[code]
 def wire(self,op,**kw):return req(op,**({'boot':self.ingress.boot,'epoch':self.epoch,'owner':self.ingress.owner}|kw))
 def raw(self,b,ingress=None):
  a=C.create_string_buffer(124);q=self.l.atlas_durable_exchange(self.s,C.byref(ingress if ingress is not None else self.ingress),self.now,b,len(b),a,124)
  assert q==0,q
  return bytes(a)
 def call(self,op,**kw):return decode(self.raw(self.wire(op,**kw)))
 def fill(self,name,payload,replace=False):
  r=self.call(BEGIN,name=name.encode(),offset=len(payload),payload=md(payload),flags=int(replace));assert r['code']=='OK',r
  t=r['txid']
  for i in range(0,len(payload),512):assert self.call(CHUNK,txid=t,offset=i,payload=payload[i:i+512])['code']=='OK'
  return t
 def recover(self):
  out=Rcp();kind=C.c_uint8(99)
  c=self.l.atlas_durable_recover(self.s,C.byref(kind),C.byref(out))
  return c,kind.value,pyr(out) if out.sectors else None
 def finish(self,drained=1,restart=False,foreign=None):
  g=None if restart else C.byref(foreign or self.ingress)
  return self.l.atlas_durable_finish(self.s,g,drained)
 def needs_restart(self):return self.l.atlas_durable_restart_required(self.s)
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.t=tempfile.TemporaryDirectory();cls.lib=Path(cls.t.name)/'durable.so';build(cls.lib,os.environ.get('ATLAS_DURABLE_SOURCE'));cls.l=load(cls.lib)
 @classmethod
 def tearDownClass(cls):cls.t.cleanup()
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);self.jroot=self.root/'journal';self.jroot.mkdir(mode=0o700)
  self.io=JournalIO();self.store=GenerationStore.initialize(self.root/'store',build_image({'A.TXT':b'a'}),io=self.io);self.old=self.store.read()
 def tearDown(self):self.t.cleanup()
 def init(self):return J(self.l,self.jroot,NEW)
 def reopen(self,hook=None):return J(self.l,self.jroot,OPEN,hook)
 def adapter(self,j):return Adapter(self.l,j,self.store,self.io)
 def test_one_save_proposal_before_pointer_then_explicit_drain(self):
  with self.init() as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');self.assertEqual(a.bind(lease=2),'BUSY');a.ingress.lease=1
   t=a.fill('B.TXT',b'abc');r=a.call(COMMIT,txid=t)
   self.assertEqual(r['outcome'],'COMMITTED');self.assertEqual(a.call(COMMIT,txid=t),r)
   d=j.snapshot();self.assertEqual((d['phase'],d['prior'],d['proposed'],d['observed']),(RESOLVED,self.old.receipt,self.store.read().receipt,self.store.read().receipt))
   self.assertEqual((a.saves,self.io.notes,self.io.replaces),(1,1,1))
   self.assertEqual(a.call(RELEASE,txid=t)['code'],'OK')
   self.assertEqual(a.finish(0),FENCE);self.assertEqual(a.bind(lease=2),'BUSY');a.ingress.lease=1
   self.assertEqual(a.finish(foreign=Ingress(a.ingress.boot,2,1)),STALE)
   self.assertEqual(a.finish(),OK);self.assertEqual(j.snapshot()['phase'],CLEAR)
   self.assertEqual(a.bind(lease=1),'STALE_GRANT')
   self.assertEqual(a.bind(self.old.receipt,lease=2),'STALE_GENERATION')
   self.assertEqual(a.bind(lease=2),'STALE_GRANT')
   self.assertEqual(a.bind(lease=3),'OK')
   self.assertEqual(a.finish(),OK)
  self.assertEqual(self.store.read_retained(self.old.receipt),self.old)
 def test_unknown_after_pointer_replay_fenced_and_recovered(self):
  with self.init() as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');t=a.fill('U.TXT',b'unk')
   self.io.error='after-pointer';r=a.call(COMMIT,txid=t);self.assertEqual(r['outcome'],'UNKNOWN');self.assertEqual(a.call(COMMIT,txid=t),r)
   self.assertEqual(j.snapshot()['phase'],PENDING);self.assertEqual(a.saves,1)
   self.assertEqual(a.call(RELEASE,txid=t)['code'],'UNCERTAIN');self.assertEqual(a.finish(),FENCE)
   self.io.error=None;self.assertEqual(a.recover(),(OK,PROPOSED,self.store.read().receipt))
   self.assertEqual(a.finish(),OK);self.assertEqual(a.saves,1);self.assertEqual(j.snapshot()['phase'],CLEAR)
   self.assertFalse(a.needs_restart());self.assertEqual(a.bind(lease=2),'OK')
 def test_precommit_failure_exact_prior(self):
  with self.init() as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');t=a.fill('X.TXT',b'x');self.io.error='pointer-synced'
   r=a.call(COMMIT,txid=t);self.assertEqual(r['outcome'],'UNCHANGED')
   self.assertEqual(j.snapshot()['phase'],RESOLVED);self.assertEqual(j.snapshot()['outcome'],PRIOR)
   self.io.error=None;self.assertEqual(a.finish(),OK);self.assertEqual(a.saves,1);self.assertEqual(self.store.read(),self.old)
 def test_backing_contract_violation_missing_prepublication_note(self):
  with self.init() as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');t=a.fill('WRONG.TXT',b'x');self.io.skip=True
   r=a.call(COMMIT,txid=t);self.assertEqual(r['outcome'],'UNKNOWN');self.assertEqual(a.saves,1)
   self.assertEqual(j.snapshot()['phase'],PENDING);self.assertIsNone(j.snapshot()['proposed'])
   self.assertEqual(a.recover()[:2],(MANUAL,OTHER));self.assertEqual(a.finish(),FENCE)
   self.assertEqual(a.bind(lease=2),'BUSY')
 def test_proposal_persist_failure_never_replaces(self):
  with self.init():pass
  def hook(_,op,step):return int(op==3 and step==4)
  with self.reopen(hook) as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');t=a.fill('X.TXT',b'x');r=a.call(COMMIT,txid=t)
   self.assertEqual(r['outcome'],'UNKNOWN');self.assertEqual(self.io.replaces,0);self.assertEqual(self.store.read(),self.old)
   self.assertEqual(a.saves,1);self.assertEqual(j.state()[0],FENCE)
  with self.reopen() as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'UNCERTAIN');self.assertEqual(a.recover(),(OK,PRIOR,self.old.receipt))
   self.assertEqual(a.finish(restart=True),OK);self.assertEqual(a.bind(),'OK')
 def test_resolution_sync_failure_never_reports_success(self):
  with self.init():pass
  def hook(_,op,step):return int(op==4 and step==7)
  with self.reopen(hook) as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');t=a.fill('X.TXT',b'x');q=a.call(COMMIT,txid=t)
   self.assertEqual(q['outcome'],'UNKNOWN');self.assertEqual(a.saves,1);self.assertEqual(j.state()[0],FENCE)
   self.assertIn('X.TXT',{e.name for e in parse_image(self.store.read().image).entries})
  with self.reopen() as j,self.adapter(j) as a:
   actual=self.store.read();self.assertEqual(j.snapshot()['phase'],RESOLVED)
   self.assertEqual(a.recover(),(OK,PROPOSED,actual.receipt));self.assertEqual(a.finish(restart=True),OK)
 def test_failed_intent_no_backing_invocation(self):
  with self.init():pass
  def hook(_,op,step):return int(op==2 and step==7)
  with self.reopen(hook) as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');t=a.fill('X.TXT',b'x');r=a.call(COMMIT,txid=t)
   self.assertEqual(r['outcome'],'UNKNOWN');self.assertEqual(a.saves,0);self.assertEqual(self.store.read(),self.old)
  with self.reopen() as j,self.adapter(j) as a:
   self.assertEqual(j.snapshot()['phase'],PENDING);self.assertEqual(a.recover(),(OK,PRIOR,self.old.receipt))
   self.assertEqual(a.finish(restart=True),OK)
 def test_one_core_per_journal_boot_even_after_destroy(self):
  with self.init() as j:
   a=self.adapter(j)
   try:
    self.assertFalse(self.l.atlas_durable_create(j.h,C.byref(a.backend),10000))
    self.assertEqual(a.bind(),'OK');self.assertEqual(a.finish(),OK)
   finally:a.close()
   self.assertFalse(self.l.atlas_durable_create(j.h,C.byref(a.backend),10000))
  with self.reopen() as j,self.adapter(j) as a:self.assertEqual(a.bind(),'OK')
 def test_immediate_trusted_revoke_before_drain(self):
  with self.init() as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');t=a.fill('X.TXT',b'x')
   self.assertEqual(self.l.atlas_durable_revoke(a.s,C.byref(Ingress(1,2,1))),STALE)
   self.assertEqual(self.l.atlas_durable_revoke(a.s,C.byref(a.ingress)),OK)
   self.assertEqual(a.call(COMMIT,txid=t)['code'],'STALE_GRANT');self.assertEqual(a.saves,0)
   self.assertEqual(a.finish(0),FENCE);self.assertEqual(a.finish(),OK)
   self.assertEqual(a.bind(lease=2),'OK')
 def test_noop_does_not_require_new_generation_note(self):
  with self.init() as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');t=a.fill('A.TXT',b'a',replace=True);r=a.call(COMMIT,txid=t)
   self.assertEqual(r['outcome'],'COMMITTED');self.assertEqual(self.io.notes,0);self.assertEqual(j.snapshot()['outcome'],PRIOR)
   self.assertEqual(a.finish(),OK);self.assertEqual(self.store.read(),self.old)
 def test_unrelated_generation_never_drains_resolution(self):
  with self.init() as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');t=a.fill('B.TXT',b'b');self.assertEqual(a.call(COMMIT,txid=t)['outcome'],'COMMITTED')
   other=self.store.update(self.store.read().receipt,{'EXTERNAL.TXT':b'c'})
   self.assertEqual(a.finish(),MANUAL);self.assertEqual(j.snapshot()['phase'],RESOLVED)
   self.assertEqual(a.recover(),(MANUAL,OTHER,other.receipt))
 def test_core_unknown_without_proposal_requires_new_boot(self):
  with self.init() as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');t=a.fill('X.TXT',b'x');a.fail_before_callback=True
   self.assertEqual(a.call(COMMIT,txid=t)['outcome'],'UNKNOWN')
   self.assertEqual(a.recover(),(OK,PRIOR,self.old.receipt));self.assertEqual(a.finish(),OK)
   self.assertTrue(a.needs_restart());self.assertEqual(a.bind(lease=2),'UNCERTAIN')
  with self.reopen() as j,self.adapter(j) as a:
   self.assertEqual(a.bind(boot=1),'STALE_GRANT');self.assertEqual(a.bind(boot=2),'OK')
 def test_malformed_never_creates_intent_and_uncommitted_revoke(self):
  with self.init() as j,self.adapter(j) as a:
   self.assertEqual(a.bind(),'OK');t=a.fill('B.TXT',b'x')
   bad=bytearray(a.wire(COMMIT,txid=t));bad[-1]^=1
   self.assertEqual(decode(a.raw(bytes(bad)))['code'],'BAD_FRAME')
   self.assertEqual(j.snapshot()['phase'],CLEAR);self.assertEqual(a.saves,0)
   self.assertEqual(a.finish(0),FENCE);self.assertEqual(a.finish(),OK);self.assertEqual(self.store.read(),self.old)
 def test_actual_process_death_before_and_after_pointer(self):
  for mode in ('before-pointer','after-pointer','pointer-dir-synced','before-final-read','after-reply','before-save'):
   root=self.root/mode;root.mkdir();jr=root/'journal';jr.mkdir(mode=0o700)
   store=GenerationStore.initialize(root/'store',build_image({'A.TXT':b'a'}));old=store.read()
   proc=subprocess.run([sys.executable,__file__,'--child',str(self.lib),str(root),mode],timeout=20)
   self.assertEqual(proc.returncode,81,(mode,proc.returncode))
   actual=store.read();new_visible=mode not in ('before-pointer','before-save')
   self.assertEqual(actual.receipt!=old.receipt,new_visible)
   with J(self.l,jr,OPEN) as j,Adapter(self.l,j,store,JournalIO()) as a:
    self.assertEqual(j.snapshot()['boot'],2);self.assertIn(j.snapshot()['phase'],(PENDING,RESOLVED))
    self.assertEqual(a.bind(),'UNCERTAIN')
    self.assertEqual(a.recover(),(OK,PROPOSED if new_visible else PRIOR,actual.receipt))
    self.assertEqual(a.finish(restart=True),OK)
    self.assertEqual(a.bind(boot=1),'STALE_GRANT');self.assertEqual(a.bind(boot=2),'OK')
    self.assertEqual(a.saves,0)
   self.assertEqual(store.read_retained(old.receipt),old)
def child(lib,root,mode):
 l=load(lib);root=Path(root);io=JournalIO();store=GenerationStore(root/'store',io=io)
 def hook(_,op,step):
  if mode=='before-save' and op==2 and step==7:os._exit(81)
  return 0
 with J(l,root/'journal',NEW,hook) as j,Adapter(l,j,store,io) as a:
  assert a.bind()=='OK';t=a.fill('B.TXT',b'durable')
  if mode!='after-reply':io.crash=mode
  q=a.call(COMMIT,txid=t)
  if mode=='after-reply' and q['outcome']=='COMMITTED':os._exit(81)
 raise SystemExit(4)
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--child':child(sys.argv[2],sys.argv[3],sys.argv[4])
 else:unittest.main(verbosity=2)

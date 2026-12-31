"""Native POSIX AtlasFS store + durable C RPC, independent Python codec/store oracle.
All paths are synthetic regular-file test dirs; no real media access.
"""
import ctypes as C,dataclasses,errno,fcntl,hashlib,os,random,struct,subprocess,sys,tempfile,unittest
from pathlib import Path
from test_atlas_file_durable import Backend,Propose,load as load_d
from test_atlas_file_journal import J,OK,NEW,OPEN,CLEAR,PENDING,RESOLVED,PRIOR,PROPOSED,OTHER,FENCE,MANUAL
from test_atlas_file_rpc import ROOT,Rcp,Ingress,Catalog,rcp,pyr,req,decode,md,CODE,CODES,OUT,PHASE,BEGIN,CHUNK,STATUS,COMMIT,RELEASE,ABORT,GenerationStore,build_image,parse_image
from atlasfs import update_copy,MAX_SECTORS,sum16,FormatError
from atlasfs_generation import _marker
# Hook kind: checkpoint=0, read=1, write=2. Return an injected bounded errno.
HOOK=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint,C.c_uint,C.c_uint32,C.c_uint)
def build(out,source=None,flags=()):
 p=ROOT/'Software/tools'
 subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-pthread',*flags,'-I'+str(p),os.environ.get('ATLAS_JOURNAL_SOURCE',str(p/'atlas_file_journal.c')),str(p/'atlas_file_rpc.c'),os.environ.get('ATLAS_DURABLE_SOURCE',str(p/'atlas_file_durable.c')),str(source or p/'atlas_file_store.c'),'-lcrypto','-o',str(out)],check=True)
def load(p):
 l=load_d(p);j=C.c_void_p
 l.atlas_store_open.argtypes=[C.c_char_p,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,C.c_void_p,C.POINTER(j)];l.atlas_store_open.restype=C.c_uint16
 l.atlas_store_close.argtypes=[j];l.atlas_store_close.restype=None
 l.atlas_store_backend.argtypes=[j,C.POINTER(Backend)];l.atlas_store_backend.restype=C.c_int
 return l
class Store:
 def __init__(self,l,root,hook=None,blocked_read=(),blocked_write=(),retries=3):
  self.l=l;self.s=C.c_void_p();self.cb=HOOK() if hook is None else HOOK(hook)
  br=(C.c_uint16*len(blocked_read))(*blocked_read);bw=(C.c_uint16*len(blocked_write))(*blocked_write)
  self.code=l.atlas_store_open(os.fsencode(root),retries,br,len(br),bw,len(bw),self.cb,None,C.byref(self.s))
  self.backend=Backend()
  if not self.code:assert l.atlas_store_backend(self.s,C.byref(self.backend))==0
 def close(self):
  if self.s:self.l.atlas_store_close(self.s);self.s=C.c_void_p()
 def __enter__(self):assert self.code==0,self.code;return self
 def __exit__(self,*_):self.close()
class Client:
 def __init__(self,l,j,b):
  self.l=l;self.j=j;self.s=l.atlas_durable_create(j.h,C.byref(b.backend),10000);assert self.s
  self.g=Ingress(j.snapshot()['boot'],1,1);self.epoch=0
 def __enter__(self):return self
 def __exit__(self,*_):self.l.atlas_durable_destroy(self.s)
 def bind(self,r,lease=1):
  self.g.lease=lease;e=C.c_uint32(0)
  c=self.l.atlas_durable_bind(self.s,C.byref(self.g),C.byref(rcp(r)),0,C.byref(e))
  if not c:self.epoch=e.value
  return CODES[c]
 def wire(self,op,**kw):return req(op,**({'boot':self.g.boot,'epoch':self.epoch,'owner':self.g.owner}|kw))
 def raw(self,b):
  a=C.create_string_buffer(124);assert self.l.atlas_durable_exchange(self.s,C.byref(self.g),0,b,len(b),a,124)==0
  return bytes(a)
 def call(self,op,**kw):return decode(self.raw(self.wire(op,**kw)))
 def fill(self,name,payload,replace=False):
  r=self.call(BEGIN,name=name.encode(),offset=len(payload),payload=md(payload),flags=int(replace));assert r['code']=='OK',r
  t=r['txid']
  for i in range(0,len(payload),512):assert self.call(CHUNK,txid=t,offset=i,payload=payload[i:i+512])['code']=='OK'
  return t
 def finish(self,restart=False,drained=1):return self.l.atlas_durable_finish(self.s,None if restart else C.byref(self.g),drained)
 def recover(self):
  r=Rcp();kind=C.c_uint8(99);code=self.l.atlas_durable_recover(self.s,C.byref(kind),C.byref(r))
  return code,kind.value,pyr(r) if r.sectors else None
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.t=tempfile.TemporaryDirectory();cls.lib=Path(cls.t.name)/'store.so';build(cls.lib,os.environ.get('ATLAS_STORE_SOURCE'));cls.l=load(cls.lib)
 @classmethod
 def tearDownClass(cls):cls.t.cleanup()
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def pair(self,tag,files):
  p=self.root/tag;p.mkdir();jr=p/'journal';jr.mkdir(mode=0o700);store=GenerationStore.initialize(p/'store',build_image(files));return p,jr,store
 def test_exact_native_create_replace_noop_and_old_generation(self):
  p,jr,s=self.pair('main',{'Z.TXT':b'z','A.TXT':b'a','EMPTY.BIN':b''});old=s.read()
  with J(self.l,jr,NEW) as j,Store(self.l,p/'store') as b,Client(self.l,j,b) as a:
   r=old.receipt;expected=old.image
   for lease,name,data,replace in [(1,'B.TXT',b'hello',False),(2,'A.TXT',bytes(range(256))*2+b'!',True),(3,'A.TXT',bytes(range(256))*2+b'!',True),(4,'EMPTY.BIN',b'',True)]:
    self.assertEqual(a.bind(r,lease),'OK');t=a.fill(name,data,replace)
    q=a.call(COMMIT,txid=t);self.assertEqual(q['outcome'],'COMMITTED',q)
    self.assertEqual(a.call(COMMIT,txid=t),q)
    expected=update_copy(expected,{name:data},replace=replace);found=s.read()
    self.assertEqual(found.image,expected);self.assertEqual(s.read_retained(old.receipt),old)
    self.assertEqual(j.snapshot()['observed'],found.receipt);self.assertEqual(a.finish(),OK)
    r=found.receipt
   self.assertEqual(r.generation,2)
 def test_boundary_sizes_and_full_directory(self):
  for count in (0,15,16,17,255,256):
   files={f'F{i:03}.BIN':b'x'*(i%4) for i in range(count)}
   p,jr,s=self.pair(f'n{count}',files);old=s.read()
   with J(self.l,jr,NEW) as j,Store(self.l,p/'store') as b,Client(self.l,j,b) as a:
    self.assertEqual(a.bind(old.receipt),'OK');t=a.fill('NEW.TXT',b'z'*513)
    q=a.call(COMMIT,txid=t)
    if count==256:self.assertEqual((q['code'],q['outcome']),('NO_SPACE','UNCHANGED'))
    else:self.assertEqual(q['outcome'],'COMMITTED');self.assertEqual(s.read().image,update_copy(old.image,{'NEW.TXT':b'z'*513}))
    self.assertEqual(a.finish(),OK)
 def test_four_mib_exact_byte_oracle(self):
  p,jr,s=self.pair('max',{'A.TXT':b'a'});old=s.read()
  data=bytes(range(256))*16384
  with J(self.l,jr,NEW) as j,Store(self.l,p/'store') as b,Client(self.l,j,b) as a:
   self.assertEqual(a.bind(old.receipt),'OK');t=a.fill('BIG.BIN',data);q=a.call(COMMIT,txid=t);self.assertEqual(q['outcome'],'COMMITTED')
   self.assertEqual(s.read().image,update_copy(old.image,{'BIG.BIN':data}));self.assertEqual(a.finish(),OK)
 def test_blocked_write_diagnostics_and_no_pointer_change(self):
  p,jr,s=self.pair('blocked',{'A.TXT':b'a'});old=s.read()
  with J(self.l,jr,NEW) as j,Store(self.l,p/'store',blocked_write=(3,)) as b,Client(self.l,j,b) as a:
   self.assertEqual(a.bind(old.receipt),'OK');t=a.fill('B.TXT',b'z');q=a.call(COMMIT,txid=t)
   self.assertEqual((q['code'],q['outcome'],q['lba'],q['affected']),('BLOCKED_WRITE','UNCHANGED',3,b'B.TXT'))
   self.assertEqual(s.read(),old);self.assertEqual(a.finish(),OK)
 def test_bounded_write_timeout_and_transient_retry(self):
  for mode in ('timeout','transient','protected','space'):
   p,jr,s=self.pair(mode,{'A.TXT':b'a'});old=s.read();attempts=[]
   def f(_,kind,phase,lba,attempt):
    if kind==2 and phase==PHASE['image-write'] and lba==3:
     attempts.append(attempt)
     if mode=='transient' and attempt==1:return errno.EIO
     if mode=='timeout':return errno.ETIMEDOUT
     if mode=='protected':return errno.EROFS
     if mode=='space':return errno.ENOSPC
    return 0
   with J(self.l,jr,NEW) as j,Store(self.l,p/'store',hook=f) as b,Client(self.l,j,b) as a:
    self.assertEqual(a.bind(old.receipt),'OK');t=a.fill('B.TXT',b'x')
    q=a.call(COMMIT,txid=t)
    if mode=='transient':self.assertEqual(q['outcome'],'COMMITTED');self.assertEqual(attempts,[1,2])
    else:
     self.assertEqual((q['code'],q['outcome'],q['attempts'],q['lba'],q['affected']),({'timeout':'WRITE_TIMEOUT','protected':'WRITE_PROTECTED','space':'NO_SPACE'}[mode],'UNCHANGED',3 if mode=='timeout' else 1,3,b'B.TXT'))
     self.assertEqual(s.read(),old)
    self.assertEqual(a.finish(),OK)
 def test_blocked_read_and_bounded_read_retry(self):
  p,jr,s=self.pair('rblock',{'A.TXT':b'a'});old=s.read()
  # LBA3 does not exist in old generation. Refuse candidate preflight.
  with J(self.l,jr,NEW) as j,Store(self.l,p/'store',blocked_read=(3,)) as b,Client(self.l,j,b) as a:
   self.assertEqual(a.bind(old.receipt),'OK');t=a.fill('B.TXT',b'z');q=a.call(COMMIT,txid=t)
   self.assertEqual((q['code'],q['outcome'],q['lba'],q['affected']),('BLOCKED_READ','UNCHANGED',3,b'B.TXT'));self.assertEqual(a.finish(),OK)
  for mode in ('transient','timeout'):
   p,jr,s=self.pair('read-'+mode,{'A.TXT':b'a'});old=s.read();hits=[];enabled=[False]
   def hook(_,kind,phase,lba,attempt):
    if enabled[0] and kind==1 and phase==PHASE['image-readback'] and lba==3:
     hits.append(attempt)
     if mode=='timeout':return errno.ETIMEDOUT
     if attempt==1 and len(hits)==1:return errno.EIO
    return 0
   with J(self.l,jr,NEW) as j,Store(self.l,p/'store',hook=hook) as b,Client(self.l,j,b) as a:
    self.assertEqual(a.bind(old.receipt),'OK');t=a.fill('B.TXT',b'z');enabled[0]=True;q=a.call(COMMIT,txid=t)
    if mode=='timeout':
     self.assertEqual((q['code'],q['outcome'],q['lba'],q['attempts'],q['affected']),('READ_TIMEOUT','UNCHANGED',3,3,b'B.TXT'));self.assertEqual(s.read(),old)
    else:self.assertEqual(q['outcome'],'COMMITTED');self.assertEqual(hits,[1,2])
    self.assertEqual(a.finish(),OK)
 def test_prior_corrupt_marker_or_image_denied(self):
  for mode in ('marker','hash','hash-valid','canonical','symlink','hardlink','writable','fifo'):
   p,jr,s=self.pair(mode,{'A.TXT':b'a'});old=s.read();root=p/'store';img=root/old.receipt.image_name
   if mode=='marker':(root/'CURRENT').write_bytes((root/'CURRENT').read_bytes()+b'\n')
   elif mode=='hash':img.chmod(0o600);b=bytearray(img.read_bytes());b[-1]^=1;img.write_bytes(b);img.chmod(0o400)
   elif mode=='hash-valid':
    # Change valid payload and recompute all AtlasFS checksums, but keep
    # the independently supplied immutable receipt digest unchanged.
    image=build_image({'A.TXT':b'z'});img.chmod(0o600);img.write_bytes(image);img.chmod(0o400)
   elif mode=='canonical':
    # Recompute SHA and header checksum so malformed canonical layout,
    # not mere digest, is the rejecting condition (nonzero reserved word).
    b=bytearray(img.read_bytes());b[22]=1;v=struct.unpack_from('<H',b,20)[0];struct.pack_into('<H',b,20,(v-1)&65535)
    img.chmod(0o600);img.write_bytes(b);img.chmod(0o400);r=dataclasses.replace(old.receipt,sha256=hashlib.sha256(b).hexdigest());(root/'CURRENT').write_bytes(_marker(r));old=dataclasses.replace(old,receipt=r)
   elif mode=='symlink':
    data=img.read_bytes();img.unlink();elsewhere=p/'other';elsewhere.write_bytes(data);img.symlink_to(elsewhere)
   elif mode=='hardlink':os.link(img,p/'other')
   elif mode=='writable':img.chmod(0o600)
   elif mode=='fifo':img.unlink();os.mkfifo(img,0o400)
   with J(self.l,jr,NEW) as j,Store(self.l,root) as b,Client(self.l,j,b) as a:
    self.assertNotEqual(a.bind(old.receipt),'OK',mode);self.assertEqual(j.snapshot()['phase'],CLEAR)
 def test_independent_parser_corpus(self):
  files={f'F{i:02}.BIN':bytes([i])*([0,1,511,512,513][i%5]) for i in range(17)}
  base=build_image(files);rng=random.Random(0xA716);cases=[]
  def corrected(b):
   # Force checksums to be valid when the directory shape remains
   # addressable; malformed structure must still be rejected.
   ds=struct.unpack_from('<H',b,12)[0]
   if 1<=ds<=16 and (ds+1)*512<=len(b):
    struct.pack_into('<H',b,18,sum16(b[512:(ds+1)*512]))
   struct.pack_into('<H',b,20,0);struct.pack_into('<H',b,20,(-sum16(b[:512]))&65535)
   return bytes(b)
  def word(offset,value):
   b=bytearray(base);struct.pack_into('<H',b,offset,value);return corrected(b)
  cases += [word(0,0),word(4,2),word(8,65535),word(10,2),word(12,1),word(14,257),word(16,65535),word(22,1),
            word(512,0),word(514,17),word(512+30,1),word(512+20,1),word(512+22,1),
            word(544+20,0),word(544+22,0),word(544+26,65535),word(544+28,0),word(512+17*32,1)]
  b=bytearray(base);b[544+4:544+20]=b[512+4:512+20];cases.append(corrected(b))
  b=bytearray(base);b[544+5]=0;cases.append(corrected(b))
  b=bytearray(base);b[544+4]=ord('a');cases.append(corrected(b))
  b=bytearray(base);b[512+16*32+4]=ord('z');cases.append(corrected(b))
  for i in range(80):
   b=bytearray(base);idx=rng.randrange(len(b));b[idx]^=1<<rng.randrange(8);cases.append(corrected(b) if i%2 else bytes(b))
  # A genuinely different but valid payload with a consistent checksum
  # and full image digest must be accepted by both independent parsers.
  for i in range(6):cases.append(build_image({f'V{i}.BIN':bytes([i])*i}))
  valid=0;bad=0
  for i,image in enumerate(cases):
   try:parse_image(image);expected=True;valid+=1
   except FormatError:expected=False;bad+=1
   p,jr,s=self.pair(f'corpus{i}',files);old=s.read();path=p/'store'/old.receipt.image_name
   path.chmod(0o600);path.write_bytes(image);path.chmod(0o400)
   receipt=dataclasses.replace(old.receipt,sectors=len(image)//512,sha256=hashlib.sha256(image).hexdigest())
   (p/'store/CURRENT').write_bytes(_marker(receipt))
   with J(self.l,jr,NEW) as j,Store(self.l,p/'store') as b,Client(self.l,j,b) as a:
    cat=Catalog();self.assertEqual(b.backend.admit(b.backend.context,C.byref(rcp(receipt)),C.byref(cat))==0,expected,(i,expected,'direct'))
    self.assertEqual(a.bind(receipt)=='OK',expected,(i,expected,'RPC'))
  self.assertGreater(valid,0);self.assertGreater(bad,80);print(f'Independent canonical parser corpus: {valid} valid, {bad} rejected')
 def test_cooperating_lock_busy(self):
  p,jr,s=self.pair('lock',{'A.TXT':b'a'});old=s.read()
  with open(p/'store/.atlas-lock','r+b') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   with J(self.l,jr,NEW) as j,Store(self.l,p/'store') as b,Client(self.l,j,b) as a:self.assertEqual(a.bind(old.receipt),'BUSY')
 def test_actual_failure_cutover_and_recovery(self):
  for phase in ('image-synced','image-verified','generation-dir-synced','pointer-synced','pointer-verified','before-commit','pointer-commit','pointer-replaced','pointer-dir-synced','before-final-read'):
   p,jr,s=self.pair(phase,{'A.TXT':b'a'});old=s.read();hit=[]
   def f(_,kind,ph,lba,attempt):
    if kind==0 and ph==PHASE[phase] and not hit:hit.append(True);return errno.EIO
    return 0
   with J(self.l,jr,NEW) as j,Store(self.l,p/'store',hook=f) as b,Client(self.l,j,b) as a:
    self.assertEqual(a.bind(old.receipt),'OK');t=a.fill('B.TXT',b'b')
    q=a.call(COMMIT,txid=t);self.assertTrue(hit,phase)
    after=phase in ('pointer-commit','pointer-replaced','pointer-dir-synced','before-final-read')
    if after:
     self.assertEqual(q['outcome'],'UNKNOWN');self.assertEqual(a.call(COMMIT,txid=t),q)
     visible=phase!='pointer-commit';self.assertEqual(s.read().image,update_copy(old.image,{'B.TXT':b'b'}) if visible else old.image)
     self.assertEqual(a.recover(),(OK,PROPOSED if visible else PRIOR,s.read().receipt))
    else:self.assertEqual(q['outcome'],'UNCHANGED',(phase,q));self.assertEqual(s.read(),old)
    self.assertEqual(a.finish(),OK);self.assertEqual(s.read_retained(old.receipt),old)
 def test_native_callback_uncertain_and_proposal_refusal_direct(self):
  for mode in ('refuse','post-fault'):
   p,jr,s=self.pair(mode,{'A.TXT':b'a'});old=s.read();notes=[]
   @Propose
   def note(_,r):
    notes.append(pyr(r.contents));return FENCE if mode=='refuse' else OK
   def hook(_,kind,phase,lba,attempt):
    return errno.EIO if mode=='post-fault' and kind==0 and phase==PHASE['pointer-replaced'] else 0
   with Store(self.l,p/'store',hook=hook) as b:
    from test_atlas_file_rpc import Result
    r=Result();payload=(C.c_uint8*1)(ord('b'))
    self.assertEqual(b.backend.save(b.backend.context,C.byref(rcp(old.receipt)),b'B.TXT',0,payload,1,note,None,C.byref(r)),0)
    self.assertEqual(len(notes),1)
    if mode=='refuse':self.assertEqual(r.outcome,OUT['UNCHANGED']);self.assertEqual(s.read(),old)
    else:self.assertEqual(r.outcome,OUT['UNKNOWN']);self.assertEqual(pyr(r.receipt),notes[0]);self.assertEqual(s.read().receipt,notes[0])
 def test_actual_native_process_death(self):
  for phase in ('before-commit','pointer-commit','pointer-replaced','pointer-dir-synced','reply'):
   p,jr,s=self.pair(phase,{'A.TXT':b'a'});old=s.read()
   proc=subprocess.run([sys.executable,__file__,'--child',str(self.lib),str(p),phase],timeout=10)
   self.assertEqual(proc.returncode,82,(phase,proc.returncode))
   current=s.read()
   self.assertEqual(current.image,old.image if phase in ('before-commit','pointer-commit') else update_copy(old.image,{'B.TXT':b'b'}))
   with J(self.l,jr,OPEN) as j,Store(self.l,p/'store') as b,Client(self.l,j,b) as a:
    self.assertEqual(a.bind(current.receipt),'UNCERTAIN');self.assertEqual(a.recover(),(OK,PRIOR if phase in ('before-commit','pointer-commit') else PROPOSED,current.receipt))
    self.assertEqual(a.finish(restart=True),OK);self.assertEqual(a.bind(current.receipt),'OK')
   self.assertEqual(s.read_retained(old.receipt),old)
def child(lib,p,phase):
 l=load(lib);p=Path(p);old=GenerationStore(p/'store').read()
 def hook(_,kind,ph,lba,attempt):
  if phase!='reply' and kind==0 and ph==PHASE[phase]:os._exit(82)
  return 0
 with J(l,p/'journal',NEW) as j,Store(l,p/'store',hook=hook) as b,Client(l,j,b) as a:
  assert a.bind(old.receipt)=='OK';t=a.fill('B.TXT',b'b');q=a.call(COMMIT,txid=t)
  if phase=='reply' and q['outcome']=='COMMITTED':os._exit(82)
 raise SystemExit(4)
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--child':child(sys.argv[2],sys.argv[3],sys.argv[4])
 else:unittest.main(verbosity=2)

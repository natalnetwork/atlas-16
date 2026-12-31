"""Actual guarded journal sidecar for independently observed board reset identity.
Only disposable regular directories, never a physical reset/provider.
"""
import ctypes as C,hashlib,os,struct,tempfile,unittest
from pathlib import Path
from test_atlas_file_journal import J,build,load,OK,NEW,OPEN,STALE,CORRUPT,FENCE,IO
MARKER='BOARD.ABR';TEMP='.board-reset.tmp';SIZE=160;OP_RESET=6
class Receipt(C.Structure):
 _fields_=[('event',C.c_uint64),('kernel_boot',C.c_uint8*16),('bitstream',C.c_uint8*32),
           ('qsys_map',C.c_uint8*32),('exclusive_session',C.c_uint8*16)]
OBS=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_int,C.POINTER(Receipt))
def arr(size,n):return (C.c_uint8*size)(*[n]*size)
def receipt(event=1,kernel=1,token=2,bit=3,qmap=4):
 return Receipt(event,arr(16,kernel),arr(32,bit),arr(32,qmap),arr(16,token))
class Provider:
 def __init__(self,r=None):
  self.current=r or receipt();self.fresh=True;self.available=True;self.calls=[];self.change_at=None;self.change_to=None;self.lose_fresh_at=None
  self.cb=OBS(self.read)
 def read(self,ctx,fresh,out):
  self.calls.append(fresh)
  if self.change_at==len(self.calls):self.current=self.change_to
  if self.lose_fresh_at==len(self.calls):self.fresh=False
  if not self.available or (fresh and not self.fresh):return -1
  out[0]=self.current;return 0
def decode(raw):
 assert len(raw)==SIZE and raw[:8]==b'ABR1\x01\0\0\0' and hashlib.sha256(raw[:128]).digest()==raw[128:]
 g,boot,event=struct.unpack_from('<QQQ',raw,8)
 return g,boot,event,raw[32:48],raw[48:80],raw[80:112],raw[112:128]
def bind(l,j,create,p,bit=3,qmap=4):
 generation=C.c_uint64(999)
 rc=l.atlas_journal_bind_board_reset(j.h,create,arr(32,bit),arr(32,qmap),p.cb,None,C.byref(generation))
 return rc,generation.value
def state(l,j):
 generation=C.c_uint64(999)
 rc=l.atlas_journal_board_reset_state(j.h,C.byref(generation))
 return rc,generation.value
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();lib=Path(cls.tmp.name)/'journal.so'
  build(lib,os.environ.get('ATLAS_RESET_JOURNAL_SOURCE'));cls.l=load(lib)
  cls.l.atlas_journal_bind_board_reset.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,OBS,C.c_void_p,C.POINTER(C.c_uint64)]
  cls.l.atlas_journal_bind_board_reset.restype=C.c_int
  cls.l.atlas_journal_board_reset_state.argtypes=[C.c_void_p,C.POINTER(C.c_uint64)]
  cls.l.atlas_journal_board_reset_state.restype=C.c_int
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def setUp(self):
  self.d=tempfile.TemporaryDirectory();self.root=Path(self.d.name)/'j';self.root.mkdir(mode=0o700)
 def tearDown(self):self.d.cleanup()
 def open(self,create=0,hook=None):return J(self.l,self.root,create,hook)
 def test_01_durable_generation_and_replay(self):
  with self.open(NEW) as j:
   p=Provider();self.assertEqual(state(self.l,j),(STALE,0))
   self.assertEqual(bind(self.l,j,NEW,p),(OK,1))
   self.assertEqual(decode((self.root/MARKER).read_bytes()),(1,1,1,b'\1'*16,b'\3'*32,b'\4'*32,b'\2'*16))
   self.assertEqual(p.calls[:3],[1,1,1])
   self.assertEqual(state(self.l,j),(OK,1));p.fresh=False
   self.assertEqual(state(self.l,j),(OK,1));self.assertEqual(p.calls[-2:],[0,0])
   self.assertNotEqual(bind(self.l,j,NEW,p)[0],OK)
  with self.open() as j:
   for event in (1,0):
    p=Provider(receipt(event=event,token=9));self.assertNotEqual(bind(self.l,j,OPEN,p)[0],OK)
   self.assertEqual(bind(self.l,j,OPEN,Provider(receipt(event=2,token=9))),(OK,2))
   self.assertEqual(decode((self.root/MARKER).read_bytes())[:3],(2,2,2))
  with self.open() as j:
   self.assertEqual(bind(self.l,j,OPEN,Provider(receipt(event=1,kernel=8))),(OK,3))
   self.assertEqual(decode((self.root/MARKER).read_bytes())[:4],(3,3,1,b'\10'*16))
 def test_02_fresh_and_pinned_profile(self):
  with self.open(NEW) as j:
   for p in (Provider(receipt(event=0)),Provider(receipt(kernel=0)),Provider(receipt(token=0)),Provider(receipt(bit=0)),Provider(receipt(qmap=0)),Provider(receipt(bit=9)),Provider(receipt(qmap=9))):
    self.assertNotEqual(bind(self.l,j,NEW,p)[0],OK);self.assertFalse((self.root/MARKER).exists())
   p=Provider();p.fresh=False
   self.assertNotEqual(bind(self.l,j,NEW,p)[0],OK);self.assertFalse((self.root/MARKER).exists())
   self.assertEqual(bind(self.l,j,NEW,Provider()),(OK,1))
 def test_03_sticky_live_loss(self):
  kinds=('event','kernel','bit','map','token','unavailable','marker','torn')
  for i,kind in enumerate(kinds):
   self.root=Path(self.d.name)/f'j{i}';self.root.mkdir(mode=0o700)
   with self.open(NEW) as j:
    p=Provider();self.assertEqual(bind(self.l,j,NEW,p),(OK,1));raw=(self.root/MARKER).read_bytes()
    if kind=='unavailable':p.available=False
    elif kind=='marker':(self.root/MARKER).unlink()
    elif kind=='torn':p.change_at=len(p.calls)+2;p.change_to=receipt(event=7)
    else:p.current=receipt(**{kind if kind!='map' else 'qmap':7})
    self.assertEqual(state(self.l,j),(FENCE,0))
    p.available=True;p.current=receipt();p.change_at=None
    if kind=='marker':(self.root/MARKER).write_bytes(raw)
    self.assertEqual(state(self.l,j),(FENCE,0));self.assertEqual(j.state()[0],FENCE)
    self.assertEqual(j.begin(boot=1),(FENCE,0))
 def test_04_no_implicit_creation_or_bad_marker(self):
  with self.open(NEW):pass
  with self.open() as j:
   self.assertNotEqual(bind(self.l,j,NEW,Provider())[0],OK)
   self.assertNotEqual(bind(self.l,j,OPEN,Provider())[0],OK)
   self.assertFalse((self.root/MARKER).exists())
  for i,kind in enumerate(('corrupt','missing','symlink','hardlink','fifo','temp')):
   self.root=Path(self.d.name)/f'bad{i}';self.root.mkdir(mode=0o700)
   with self.open(NEW) as j:self.assertEqual(bind(self.l,j,NEW,Provider()),(OK,1))
   path=self.root/MARKER;raw=path.read_bytes()
   if kind=='corrupt':
    b=bytearray(raw);b[5]=1;b[128:]=hashlib.sha256(b[:128]).digest();path.write_bytes(b)
   elif kind=='temp':(self.root/TEMP).write_bytes(b'uncertain')
   else:
    path.unlink();other=Path(self.d.name)/f'other{i}';other.write_bytes(raw);other.chmod(0o600)
    if kind=='symlink':path.symlink_to(other)
    elif kind=='hardlink':os.link(other,path)
    elif kind=='fifo':os.mkfifo(path,0o600)
   with self.open() as j:
    self.assertNotEqual(bind(self.l,j,OPEN,Provider(receipt(event=2)))[0],OK)
   if kind in ('symlink','hardlink'):self.assertEqual(other.read_bytes(),raw)
 def test_05_persist_faults_and_ambiguous_retry(self):
  for step in range(1,8):
   self.root=Path(self.d.name)/f'f{step}';self.root.mkdir(mode=0o700)
   with self.open(NEW) as j:self.assertEqual(bind(self.l,j,NEW,Provider()),(OK,1))
   def hook(_,op,phase):return int(op==OP_RESET and phase==step)
   with self.open(hook=hook) as j:
    p=Provider(receipt(event=2));self.assertEqual(bind(self.l,j,OPEN,p),(IO,0))
    self.assertEqual(j.state()[0],FENCE);self.assertEqual(state(self.l,j),(FENCE,0))
   raw=(self.root/MARKER).read_bytes();g,boot,event,*_=decode(raw)
   self.assertEqual((g,boot,event),(2,2,2) if step>=6 else (1,1,1))
   with self.open() as j:
    # No automatic repair of an uncertain staged record.
    self.assertNotEqual(bind(self.l,j,OPEN,Provider(receipt(event=2)))[0],OK)
    if step>=6:self.assertEqual(bind(self.l,j,OPEN,Provider(receipt(event=3))),(OK,3))
 def test_06_provider_changes_during_commit(self):
  for sample in (2,3):
   self.root=Path(self.d.name)/f'change{sample}';self.root.mkdir(mode=0o700)
   with self.open(NEW) as j:
    p=Provider();p.change_at=sample;p.change_to=receipt(event=2)
    self.assertEqual(bind(self.l,j,NEW,p),(IO,0));self.assertEqual(j.state()[0],FENCE)
    self.assertEqual((self.root/MARKER).exists(),sample==3)
 def test_07_stale_boot_binding_and_changed_main_record(self):
  with self.open(NEW) as j:
   self.assertEqual(bind(self.l,j,NEW,Provider()),(OK,1))
  path=self.root/MARKER
  b=bytearray(path.read_bytes());struct.pack_into('<Q',b,16,2)
  b[128:]=hashlib.sha256(b[:128]).digest();path.write_bytes(b)
  with self.open() as j:
   self.assertEqual(bind(self.l,j,OPEN,Provider(receipt(event=2))),(STALE,0))
  self.root=Path(self.d.name)/'changed';self.root.mkdir(mode=0o700)
  with self.open(NEW) as j:
   from test_atlas_file_journal import edit_marker
   edit_marker(self.root,16,struct.pack('<Q',1))
   self.assertEqual(bind(self.l,j,NEW,Provider()),(CORRUPT,0))
   self.assertFalse((self.root/TEMP).exists())
 def test_08_freshness_lost_before_publication(self):
  with self.open(NEW) as j:
   p=Provider();p.lose_fresh_at=2
   self.assertEqual(bind(self.l,j,NEW,p),(IO,0))
   self.assertFalse((self.root/MARKER).exists())
   self.assertEqual(j.state()[0],FENCE)
 def test_09_pending_journal_preserved(self):
  with self.open(NEW) as j:
   self.assertEqual(bind(self.l,j,NEW,Provider()),(OK,1))
   self.assertEqual(j.begin(),(OK,1));pending=j.snapshot()
  with self.open() as j:
   self.assertEqual(bind(self.l,j,OPEN,Provider(receipt(event=2))),(OK,2))
   now=j.snapshot();self.assertEqual(now['phase'],pending['phase']);self.assertEqual(now['serial'],pending['serial'])
   self.assertEqual(now['prior'],pending['prior']);self.assertEqual(now['digest'],pending['digest'])
if __name__=='__main__':unittest.main()

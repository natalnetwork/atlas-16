"""Private host coordinator with actual ADC1/C durable C store.
The mailbox and native witness are explicit coherent fixtures here;
CPU/AFSB/ADW1 RTL is covered separately. No physical media.
"""
import ctypes as C, tempfile, subprocess, struct, errno, os
from pathlib import Path
from test_atlas_file_rpc import ROOT,Rcp,Ingress,rcp,pyr,CODE,OUT,Result,PHASE,GenerationStore,build_image,md
from test_atlas_file_journal import J,NEW,CLEAR,RESOLVED,PENDING,PROPOSED
from test_atlas_file_store import load,Store
from test_atlas_file_supervisor import Status,STEP,LIVE,Transport,SNAP,ARM,CLAIM,READ,RBEGIN,WRITE,PUBLISH,REVOKE,OK,WAIT,FAULT,NEEDS,IDLE,QUEUED,CLAIMED,RESPONSE,READY,FENCED
from test_atlas_native_doc_wire import Observe,Provider,frame,reply
P=C.c_void_p
PIN=md(b'fixture writer')
class Case:
 def __init__(self,l,root,hook=None,blocked=(),jobs=False):
  root.mkdir();(root/'j').mkdir(mode=0o700)
  self.store=GenerationStore.initialize(root/'s',build_image({'OLD.TXT':b'a'}));self.old=self.store.read()
  self.j=J(l,root/'j',NEW);self.b=Store(l,root/'s',hook=hook,blocked_write=blocked)
  self.g=Ingress(self.j.snapshot()['boot'],1,7);self.r=rcp(self.old.receipt)
  self.l=l;self.s=None;self.route=None;self.status=Status();self.status.quiescent=1
  self.payload=b'';self.out=bytearray();self.enabled=True;self.fault=None;self.snapshots=0;self.now=1;self.observe_scope=1;self.version=1;self.data=b''
  @STEP
  def step(_,act,g,mid,w,o):
   st=self.status
   if act==SNAP:
    self.snapshots+=1
    if self.fault and self.fault(self):return -1
   elif act==ARM:
    st.tag=g.contents;st.armed=1;st.quiescent=0;st.phase=IDLE
   elif act==REVOKE:
    self.status=st=Status();st.phase=FENCED;st.quiescent=1
   elif act==CLAIM:
    assert st.phase==QUEUED and mid==st.id;st.phase=CLAIMED;st.request=0
   elif act==READ:
    assert st.phase==CLAIMED and st.host_words<282
    st.word=struct.unpack_from('<H',self.payload,st.host_words*2)[0];st.host_words+=1;st.read_valid=1
   elif act==RBEGIN:
    assert st.phase==CLAIMED;st.phase=RESPONSE;st.host_words=0;st.word=st.read_valid=0;self.out.clear()
   elif act==WRITE:
    assert st.phase==RESPONSE;st.host_words+=1;self.out+=struct.pack('<H',w)
   elif act==PUBLISH:
    assert st.host_words==62;st.phase=READY;st.cpu_words=0
   else:raise AssertionError(act)
   o[0]=st;return 0
  @LIVE
  def live(_,g,r):return int(self.enabled and (g.contents.boot,g.contents.lease,g.contents.owner)==(self.g.boot,self.g.lease,self.g.owner) and pyr(r.contents)==self.old.receipt)
  @Observe
  def observe(_,o):
   r=o.contents.record;r.ingress=self.g;r.receipt=self.r;r.writer_digest[:]=PIN;r.version=self.version;r.active_mode=1;r.active_bank=0;o.contents.scope=self.observe_scope
   if self.observe_scope==1:r.marker=r.frozen=r.exclusive=1;r.owner=self.g.owner;r.mode=1;r.length=len(self.data)
   else:r.scrubbed=1;r.exclusive=int(self.observe_scope==2)
   return 0
  self.callbacks=(step,live,observe);self.t=Transport(None,step,live);self.p=Provider(None,observe)
  self.s=l.atlas_sup_create(self.j.h,C.byref(self.b.backend),C.byref(self.t),10000);assert self.s
  self.route=l.atlas_native_doc_route_create((C.c_uint8*32).from_buffer_copy(PIN),C.byref(self.p));assert self.route
  if jobs:assert l.atlas_native_doc_route_enable_jobs(self.route)==OK
  assert l.atlas_native_doc_route_attach(self.route,self.s)==OK
  assert l.atlas_sup_finish(self.s)==OK
  e=C.c_uint32();code=C.c_uint16();assert l.atlas_sup_bind(self.s,C.byref(self.g),C.byref(self.r),0,C.byref(e),C.byref(code))==OK;self.ep=e.value
 def start(self,data,release_ack=True):
  self.data=data;self.observe_scope=1
  raw=data.ljust(1024,b'\0')
  for off in (0,512):
   self.send(frame(self.g,self.ep,self.version,1,len(data),off,raw[off:off+512]))
  self.observe_scope=2;self.send(frame(self.g,self.ep,self.version,1,len(data),1024,bytes(512),2),release_ack)
 def send(self,p,ack=True):
  st=self.status;assert st.phase==IDLE and st.armed
  st.phase=QUEUED;st.id+=1;st.cpu_words=282;st.request=1;self.payload=p
  assert self.l.atlas_sup_pump(self.s,self.now)==OK
  assert st.phase==READY and len(self.out)==124
  if ack:self.ack()
 def ack(self):
  st=self.status;assert st.phase==READY
  st.phase=IDLE;st.cpu_words=st.host_words=st.request=st.read_valid=st.word=0
 def save(self,name=b'NEW.TXT',replace=0,now=2):
  r=Result();code=self.l.atlas_native_doc_route_save(self.route,name,replace,now,C.byref(r))
  assert code==r.code,(code,r.code);return r
 def finish(self):return self.l.atlas_sup_finish(self.s)
 def close(self):
  self.l.atlas_sup_destroy(self.s);self.l.atlas_native_doc_route_destroy(self.route);self.b.close();self.j.close()
def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);src=ROOT/'Software/tools';so=d/'save.so'
  subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-pthread','-I',str(src),*[os.environ.get('ATLAS_SAVE_ROUTE_SOURCE',str(src/x)) if x=='atlas_native_doc_route.c' else os.environ.get('ATLAS_SAVE_SUP_SOURCE',str(src/x)) if x=='atlas_file_supervisor.c' else str(src/x) for x in ('atlas_file_journal.c','atlas_file_rpc.c','atlas_file_durable.c','atlas_file_store.c','atlas_document_capture.c','atlas_native_doc_wire.c','atlas_native_doc_route.c','atlas_file_supervisor.c')],'-lcrypto','-o',str(so)],check=True)
  l=load(so)
  l.atlas_sup_create.argtypes=[P,P,C.POINTER(Transport),C.c_uint32];l.atlas_sup_create.restype=P
  l.atlas_sup_destroy.argtypes=[P];l.atlas_sup_destroy.restype=None
  l.atlas_sup_bind.argtypes=[P,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint16)];l.atlas_sup_pump.argtypes=[P,C.c_uint64];l.atlas_sup_finish.argtypes=[P]
  l.atlas_sup_recover.argtypes=[P,C.POINTER(C.c_uint8),C.POINTER(Rcp)]
  l.atlas_native_doc_route_create.argtypes=[C.POINTER(C.c_uint8),C.POINTER(Provider)];l.atlas_native_doc_route_create.restype=P
  l.atlas_native_doc_route_attach.argtypes=[P,P];l.atlas_native_doc_route_destroy.argtypes=[P];l.atlas_native_doc_route_destroy.restype=None
  l.atlas_native_doc_route_save.argtypes=[P,C.c_char_p,C.c_int,C.c_uint64,C.POINTER(Result)];l.atlas_native_doc_route_save.restype=C.c_uint16
  l.atlas_sup_doc_save.argtypes=[P,P,C.c_char_p,C.c_int,C.c_uint64,C.POINTER(Result)];l.atlas_sup_doc_save.restype=C.c_uint16
  c=Case(l,d/'ack')
  try:
   c.start(b'Waiting for ACK',release_ack=False);c.observe_scope=3
   r=Result();assert l.atlas_sup_doc_save(c.s,None,b'BYPASS.TXT',0,2,C.byref(r))==CODE['INPUT']
   assert c.save().code==CODE['INCOMPLETE'] and c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
   c.ack();c.observe_scope=4;assert c.save().code==CODE['INCOMPLETE']
   c.observe_scope=3;assert c.save().code==0
   assert c.store.read().image==build_image({'OLD.TXT':b'a','NEW.TXT':b'Waiting for ACK'}) and c.finish()==OK
   print('PASS wrong route context, native delivery without mailbox ACK, draining')
  finally:c.close()
  c=Case(l,d/'withdrawal')
  try:
   c.start(b'X');c.observe_scope=3;c.enabled=False;r=c.save()
   assert r.code==CODE['STALE_GRANT'] and c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
   assert l.atlas_sup_pump(c.s,3)==FAULT and c.finish()==OK
   print('PASS independent withdrawal before save')
  finally:c.close()
  c=Case(l,d/'witness')
  try:
   c.start(b'X');c.observe_scope=0;r=c.save()
   assert r.code==CODE['STALE_GRANT'] and c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
   assert l.atlas_sup_pump(c.s,3)==FAULT and c.finish()==OK
   print('PASS contradictory native return fences before store')
  finally:c.close()
  for i,data in enumerate((b'',b'abc',b'x'*513,b'y'*1024)):
   c=Case(l,d/f'normal{i}')
   try:
    c.start(data);assert c.save().code==CODE['INCOMPLETE'] # no native return yet
    assert c.j.snapshot()['phase']==CLEAR and c.store.read()==c.old
    c.observe_scope=3;r=c.save();assert (r.code,r.outcome)==(0,OUT['COMMITTED'])
    assert pyr(r.receipt)==c.store.read().receipt
    assert c.store.read().image==build_image({'OLD.TXT':b'a','NEW.TXT':data})
    assert c.j.snapshot()['phase']==RESOLVED and c.j.snapshot()['digest']==md(data)
    assert c.save().code!=0 and c.store.read().receipt.generation==1
    assert c.finish()==OK and c.j.snapshot()['phase']==CLEAR
    print('PASS size',len(data))
   finally:c.close()
  c=Case(l,d/'exists')
  try:
   c.start(b'new');c.observe_scope=3;r=c.save(b'OLD.TXT');assert r.code==CODE['EXISTS'] and r.outcome==OUT['NONE'];assert c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
   assert c.save(b'OTHER.TXT').code!=0 and c.finish()==OK
   print('PASS existing name declined, capture cannot be replayed')
  finally:c.close()
  for name,data,replace,expected_generation in ((b'OLD.TXT',b'a',1,0),(b'OLD.TXT',b'changed',1,1)):
   c=Case(l,d/f'replace{expected_generation}')
   try:
    c.start(data);c.observe_scope=3;r=c.save(name,replace);assert r.code==0 and r.outcome==OUT['COMMITTED']
    assert c.store.read().receipt.generation==expected_generation
    assert c.store.read().image==build_image({'OLD.TXT':data}) and c.finish()==OK
    print('PASS replace/no-op',expected_generation)
   finally:c.close()
  c=Case(l,d/'bad-name')
  try:
   c.start(b'X');c.observe_scope=3;r=c.save(b'../HOST');assert r.code==CODE['BAD_NAME'] and r.outcome==OUT['NONE']
   assert c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR and c.finish()==OK
   print('PASS path-like filename rejected')
  finally:c.close()
  c=Case(l,d/'concurrent')
  try:
   c.start(b'X'*513);c.observe_scope=3
   start=c.snapshots
   def inject(o):
    if o.snapshots==start+4: # post BEGIN, before first CHUNK
     o.status.phase=QUEUED;o.status.id+=1;o.status.request=1;o.status.cpu_words=282
    return False
   c.fault=inject;r=c.save();assert (r.code,r.outcome)==(CODE['UNCERTAIN'],OUT['NONE'])
   c.fault=None;assert c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR and c.finish()==OK
   print('PASS unexpected queued guest during private write, revoked without commit')
  finally:c.close()
  c=Case(l,d/'expired')
  try:
   c.start(b'X');c.observe_scope=3;r=c.save(now=10002);assert r.code==CODE['STALE_GRANT']
   assert c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR and c.finish()==OK
   print('PASS expired transport cannot save')
  finally:c.close()
  c=Case(l,d/'blocked',blocked=(3,))
  try:
   c.start(b'Q');c.observe_scope=3;r=c.save();assert (r.code,r.outcome,r.lba)==(CODE['BLOCKED_WRITE'],OUT['UNCHANGED'],3)
   assert c.store.read()==c.old and c.j.snapshot()['phase']==RESOLVED and c.finish()==OK
   print('PASS blocked sector preserved prior generation')
  finally:c.close()
  hit=[]
  def hook(_,kind,phase,lba,attempt):
   if kind==0 and phase==PHASE['pointer-replaced'] and not hit:hit.append(True);return errno.EIO
   return 0
  c=Case(l,d/'uncertain-store',hook=hook)
  try:
   c.start(b'store fault');c.observe_scope=3;r=c.save();assert hit and r.outcome==OUT['UNKNOWN'] and r.code!=0
   assert c.j.snapshot()['phase']==PENDING and c.store.read().receipt.generation==1
   assert l.atlas_sup_pump(c.s,3)==FAULT and c.save().code!=0 and c.finish()==NEEDS
   k=C.c_uint8();rr=Rcp();assert l.atlas_sup_recover(c.s,C.byref(k),C.byref(rr))==OK and k.value==PROPOSED
   assert c.finish()==OK and c.store.read().receipt.generation==1
   print('PASS actual C store uncertain pointer cutover, explicit recovery')
  finally:c.close()
  c=Case(l,d/'lost')
  try:
   c.start(b'commit then lose witness');c.observe_scope=3
   # Only fail after publication; the durable receipt survives independently
   c.fault=lambda o:o.store.read().receipt.generation==1
   r=c.save();assert r.outcome==OUT['UNKNOWN'] and r.code!=0
   c.fault=None
   assert c.store.read().receipt.generation==1 and c.j.snapshot()['phase']==RESOLVED
   assert l.atlas_sup_pump(c.s,3)==FAULT and c.save().code!=0 and c.finish()==NEEDS
   k=C.c_uint8();rr=Rcp();assert l.atlas_sup_recover(c.s,C.byref(k),C.byref(rr))==OK and k.value==PROPOSED
   assert c.finish()==OK and c.store.read().receipt.generation==1
   print('PASS lost postcommit snapshot fences, explicit recovery, no replay')
  finally:c.close()
if __name__=='__main__':main()

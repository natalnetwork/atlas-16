"""Managed guarded C service, actual AFSB+AFGE RTL, fixture ADC1/native witness.
No physical ports or real removable media. The separate CPU/ADW1 regression
covers native capture; this suite isolates managed service and joint drain."""
import argparse,ctypes as C,os,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_file_hps_service import Config,load_service,JournalReadback
from test_atlas_file_hps_link import IO,READ32,WRITE32,LIVE,Ingress,rcp,pyr,OK,WAIT,DENIED,FAULT,NEEDS,RESTART
from test_atlas_file_hps_bulk_bridge import BulkBus,make_frame,IDLE
from test_atlas_file_rpc import ROOT,Rcp,GenerationStore,build_image,md,CODE,OUT
from test_atlas_file_journal import NEW,CLEAR,RESOLVED,PENDING
from test_atlas_native_doc_wire import Observe,Provider,frame,reply
from test_atlas_native_doc_jobs import Job
P=C.c_void_p;PIN=md(b'fixture writer')
def bind_api(l):
 l.atlas_file_hps_service_open_managed_doc.argtypes=[C.POINTER(Config),C.POINTER(C.c_uint8),C.POINTER(Provider),C.POINTER(P)];l.atlas_file_hps_service_open_managed_doc.restype=C.c_int
 l.atlas_file_hps_doc_select.argtypes=[P,C.c_uint64,C.c_uint32,C.c_char_p,C.c_int];l.atlas_file_hps_doc_select.restype=C.c_uint16
 l.atlas_file_hps_doc_run.argtypes=[P,C.c_uint64,C.c_uint64];l.atlas_file_hps_doc_run.restype=C.c_uint16
 l.atlas_file_hps_doc_result.argtypes=[P,C.c_uint64,C.POINTER(Job)];l.atlas_file_hps_doc_result.restype=C.c_uint16
 l.atlas_file_hps_doc_ack.argtypes=[P,C.c_uint64];l.atlas_file_hps_doc_ack.restype=C.c_int
 return l
class Case:
 def __init__(self,l,root,cmd,open_managed=None,startup_expected=OK):
  self.l=l;self.bus=BulkBus(cmd);self.bus.counts.extend([0]*3);self.bus.op(9,8);self.service=P();self.errors=[];self.grant_fault=None;self.afsb_fault=None;self.enabled=True;self.identity=None;self.witness=None;self.scope=1;self.version=1;self.text=b'';self.now=0;self.probes=0
  root.mkdir();(root/'journal').mkdir(mode=0o700);self.store=GenerationStore.initialize(root/'store',build_image({'OLD.TXT':b'a'}));self.old=self.store.read()
  @READ32
  def rd(_,reg,out):
   try:
    out[0]=self.bus.rd(reg)
    if self.afsb_fault:return self.afsb_fault('R',reg,out[0]) or 0
    return 0
   except Exception as e:self.errors.append(e);return -1
  @WRITE32
  def wr(_,reg,val):
   try:
    self.bus.wr(reg,val)
    if self.afsb_fault:return self.afsb_fault('W',reg,val) or 0
    return 0
   except Exception as e:self.errors.append(e);return -1
  @READ32
  def grd(_,reg,out):
   try:
    out[0]=self.bus.op(12,reg,0,15)['data']
    if self.grant_fault:return self.grant_fault('R',reg,out[0]) or 0
    return 0
   except Exception as e:self.errors.append(e);return -1
  @WRITE32
  def gwr(_,reg,val):
   try:
    self.bus.op(11,reg,val,15)
    if self.grant_fault:return self.grant_fault('W',reg,val) or 0
    return 0
   except Exception as e:self.errors.append(e);return -1
  @LIVE
  def live(_,g,r):return int(self.enabled and self.identity==(g.contents.boot,g.contents.lease,g.contents.owner) and self.witness==pyr(r.contents))
  @Observe
  def observe(_,o):
   self.probes+=1;r=o.contents.record;r.ingress=self.g;r.receipt=self.r;r.writer_digest[:]=PIN;r.version=self.version;r.active_mode=1;r.active_bank=0;o.contents.scope=self.scope
   if self.scope==1:r.marker=r.frozen=r.exclusive=1;r.owner=self.g.owner;r.mode=1;r.length=len(self.text)
   else:r.scrubbed=1;r.exclusive=int(self.scope==2)
   return 0
  self.callbacks=(rd,wr,grd,gwr,live,observe);self.io=IO(None,rd,wr,live);self.gio=IO(None,grd,gwr,live);self.provider=Provider(None,observe)
  self.c=Config(os.fsencode(root/'journal'),os.fsencode(root/'store'),NEW,3,2000,10000,self.io,self.gio)
  invalid=P();assert l.atlas_file_hps_service_open_managed_doc(C.byref(self.c),(C.c_uint8*32)(),C.byref(self.provider),C.byref(invalid))!=OK and not invalid and not list((root/'journal').iterdir())
  if open_managed:assert open_managed(self)==OK
  else:assert l.atlas_file_hps_service_open_managed_doc(C.byref(self.c),(C.c_uint8*32).from_buffer_copy(PIN),C.byref(self.provider),C.byref(self.service))==OK
  self.j=JournalReadback(l,self,root/'journal');self.boot=self.j.snapshot()['boot']
  rc=self.finish();assert rc==startup_expected,(rc,self.errors,self.bus.last if hasattr(self.bus,"last") else None)
 def bind(self):
  plan=P();self.g=Ingress();self.r=Rcp();assert self.l.atlas_file_hps_owner_prepare(self.service,7,C.byref(plan))==OK
  assert self.l.atlas_file_hps_owner_view(plan,C.byref(self.g),C.byref(self.r))==OK
  self.identity=(self.g.boot,self.g.lease,self.g.owner);self.witness=pyr(self.r);self.bus.op(5,self.g.boot,self.g.lease,self.g.owner|0x10000)
  e=C.c_uint32();why=C.c_uint16();assert self.l.atlas_file_hps_owner_activate(C.byref(plan),self.now,C.byref(e),C.byref(why))==OK,(why.value,e.value);self.ep=e.value
 def select(self,i=1,name=b'NEXT.TXT',replace=0):return self.l.atlas_file_hps_doc_select(self.service,i,self.version,name,replace)
 def send(self,p,ack=True):
  make_frame(self.bus,p);self.now+=1;assert self.l.atlas_file_hps_service_pump(self.service,self.now)==OK
  raw=struct.pack('<62H',*(self.bus.op(4)['word'] for _ in range(62)))
  if ack:assert self.bus.op(2,3)['phase']==IDLE
  return raw
 def capture(self,text):
  self.text=text;self.scope=1;raw=text.ljust(1024,b'\0')
  for off in (0,512):
   r=self.send(frame(self.g,self.ep,self.version,1,len(text),off,raw[off:off+512]));reply(r,self.g,self.ep,self.version,1,len(text),off+512,1+off//512,bytes(32) if off==0 else md(text),1,self.r)
  self.scope=2;r=self.send(frame(self.g,self.ep,self.version,1,len(text),1024,bytes(512),2));reply(r,self.g,self.ep,self.version,1,len(text),1024,3,md(text),2,self.r)
 def run(self,i=1):self.now+=1;return self.l.atlas_file_hps_doc_run(self.service,i,self.now)
 def result(self,i=1):
  j=Job();code=self.l.atlas_file_hps_doc_result(self.service,i,C.byref(j));return code,j
 def finish(self):return self.l.atlas_file_hps_service_finish(self.service)
 def ack(self,i=1):return self.l.atlas_file_hps_doc_ack(self.service,i)
 def close(self):
  if self.service:self.l.atlas_file_hps_service_abandon(self.service)
  self.bus.close();assert not self.errors,self.errors

def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args();iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);l=bind_api(load_service(d/'lib.so'));exe=d/'rtl'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_file_hps_doc_service','-o',str(exe),*[str(hw/x) for x in ('atlas_ne2000_cdc_mailbox.sv','atlas_file_transport.sv','atlas_file_bulk_mover.sv','atlas_file_hps_bulk_bridge.sv','atlas_file_grant_echo.sv','atlas_file_grant_hps.sv','tb_file_hps_doc_service.sv')]],check=True)
  cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]
  c=Case(l,d/'normal',cmd)
  try:
   assert c.select()==CODE['STALE_GRANT'];c.bind();assert c.select()==0 and c.run()==CODE['INCOMPLETE'];c.capture(b'guarded doc');c.scope=4;assert c.run()==CODE['INCOMPLETE'];c.scope=3;assert c.run()==0
   code,j=c.result();assert code==0 and j.result.outcome==OUT['COMMITTED'] and j.name==b'NEXT.TXT' and pyr(j.result.receipt)==c.store.read().receipt
   assert c.store.read().image==build_image({'OLD.TXT':b'a','NEXT.TXT':b'guarded doc'}) and c.j.snapshot()['phase']==RESOLVED
   assert c.run()==CODE['TERMINAL'] and c.ack(2)!=OK and c.j.snapshot()['phase']==RESOLVED
   assert l.atlas_file_hps_service_pump(c.service,c.now+1)==DENIED and c.j.snapshot()['phase']==RESOLVED
   copy=P(c.service.value);rc=l.atlas_file_hps_service_close(C.byref(copy),1)
   if not copy:c.service=P() # a faulty close must not be double-freed by test cleanup
   assert rc==DENIED and copy.value==c.service.value
   assert c.ack()==OK and c.j.snapshot()['phase']==CLEAR and c.result()[0]==CODE['STALE_TRANSACTION']
   assert c.l.atlas_file_hps_service_release_gate(c.service)==1
   print('PASS managed exact native job persists, actual AFSB + AFGE drained',c.bus.ops,c.probes)
   prior_ops=c.bus.ops;c.version=2;c.bind();assert c.g.lease==2 and c.select()==CODE['STALE_TRANSACTION'] and c.select(i=2,name=b'NEXT.TXT',replace=1)==0
   c.capture(b'new owner job');c.scope=3;assert c.run(2)==0 and c.ack(2)==OK and c.store.read().image==build_image({'OLD.TXT':b'a','NEXT.TXT':b'new owner job'})
   print('PASS fresh managed lease, original request ID replay denied, replacement verified',c.bus.ops-prior_ops)
  finally:c.close()
  c=Case(l,d/'grant-loss',cmd)
  try:
   c.bind();assert c.select()==0;c.capture(b'keep result');c.scope=3;assert c.run()==0;code,j=c.result();assert code==0 and j.result.outcome==OUT['COMMITTED']
   c.grant_fault=lambda kind,reg,val:-1 if kind=='W' and reg==18 and val==1 else None
   assert c.ack()==FAULT and bytes(c.result()[1])==bytes(j) and c.j.snapshot()['phase']==RESOLVED and c.l.atlas_file_hps_service_release_gate(c.service)==0
   plan=P();assert c.l.atlas_file_hps_owner_prepare(c.service,7,C.byref(plan))==DENIED and not plan
   c.grant_fault=None;assert c.ack()==NEEDS and bytes(c.result()[1])==bytes(j) and c.j.snapshot()['phase']==RESOLVED
   k=C.c_uint8();rr=Rcp();assert l.atlas_file_hps_service_recover(c.service,C.byref(k),C.byref(rr))==OK and pyr(rr)==c.store.read().receipt
   assert c.ack()==OK and c.l.atlas_file_hps_service_release_gate(c.service)==1 and c.store.read().receipt.generation==1
   print('PASS AFGE stop failure retains exact result until actual joint drain',c.bus.ops)
  finally:c.close()
  c=Case(l,d/'postcommit-loss',cmd)
  try:
   c.bind();assert c.select()==0;c.capture(b'committed but grant lost');c.scope=3
   hit=[]
   def lose(kind,reg,val):
    if kind=='R' and reg==1 and c.store.read().receipt.generation==1 and not hit:hit.append(True);return -1
   c.grant_fault=lose;assert c.run()!=0 and hit;code,j=c.result();assert code==0 and j.result.outcome==OUT['UNKNOWN'] and c.store.read().receipt.generation==1
   c.grant_fault=None;assert c.ack()==NEEDS and bytes(c.result()[1])==bytes(j)
   k=C.c_uint8();rr=Rcp();assert l.atlas_file_hps_service_recover(c.service,C.byref(k),C.byref(rr))==OK and pyr(rr)==c.store.read().receipt
   assert bytes(c.result()[1])==bytes(j) and c.ack()==OK and c.store.read().receipt.generation==1
   print('PASS actual AFGE status loss after commit, exact UNKNOWN retained through recovery',c.bus.ops)
  finally:c.close()
  c=Case(l,d/'before-delivery-loss',cmd)
  try:
   c.bind();assert c.select()==0;c.capture(b'must not save');c.scope=3;c.bus.op(13,0);c.bus.op(9,32)
   assert c.run()!=0;code,j=c.result();assert code==0 and j.result.outcome==OUT['NONE'] and c.store.read()==c.old
   c.bus.op(13,1);c.bus.op(9,32);assert c.ack()==OK and c.l.atlas_file_hps_service_release_gate(c.service)==1
   print('PASS actual AFGE access loss denies before store',c.bus.ops)
  finally:c.close()
  c=Case(l,d/'withdraw',cmd)
  try:
   c.bind();assert c.select()==0;assert c.finish()==OK;code,r=c.result();assert code==0 and r.result.code==CODE['STALE_GRANT'];assert c.l.atlas_file_hps_service_release_gate(c.service)==0
   plan=P();assert c.l.atlas_file_hps_owner_prepare(c.service,7,C.byref(plan))==DENIED and not plan
   assert c.ack()==OK and c.l.atlas_file_hps_service_release_gate(c.service)==1 and c.store.read()==c.old
   print('PASS pending withdrawal prevents release or rebind until exact acknowledgement',c.bus.ops)
  finally:c.close()
if __name__=='__main__':main()

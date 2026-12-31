"""Trusted destination jobs over the real C supervisor, ADC1 and durable image.
The scope/AFSB provider is a coherent fixture. No media or guest SAVE ABI."""
import ctypes as C, tempfile, subprocess, os, errno
from pathlib import Path
from test_atlas_native_doc_save import Case,ROOT,P,PIN
from test_atlas_file_rpc import Rcp,Ingress,CODE,OUT,Result,pyr,rcp,build_image,PHASE
from test_atlas_file_supervisor import Transport,OK,FAULT,NEEDS,QUEUED
from test_atlas_file_journal import CLEAR,RESOLVED,PENDING,PROPOSED
from test_atlas_native_doc_wire import Provider,frame
from test_atlas_document_capture import Seal
from test_atlas_file_store import load
class Job(C.Structure):
 _fields_=[('id',C.c_uint64),('ingress',Ingress),('prior',Rcp),('epoch',C.c_uint32),('version',C.c_uint32),('name',C.c_char*17),('replace',C.c_uint8),('result',Result)]
def library(d):
 src=ROOT/'Software/tools';so=d/'jobs.so'
 subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-pthread','-I',str(src),*[os.environ.get('ATLAS_JOB_ROUTE_SOURCE',str(src/x)) if x=='atlas_native_doc_route.c' else str(src/x) for x in ('atlas_file_journal.c','atlas_file_rpc.c','atlas_file_durable.c','atlas_file_store.c','atlas_document_capture.c','atlas_native_doc_wire.c','atlas_native_doc_route.c','atlas_file_supervisor.c')],'-lcrypto','-o',str(so)],check=True)
 l=load(so)
 l.atlas_sup_create.argtypes=[P,P,C.POINTER(Transport),C.c_uint32];l.atlas_sup_create.restype=P
 l.atlas_sup_destroy.argtypes=[P];l.atlas_sup_destroy.restype=None
 l.atlas_sup_bind.argtypes=[P,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint16)];l.atlas_sup_pump.argtypes=[P,C.c_uint64];l.atlas_sup_finish.argtypes=[P]
 l.atlas_sup_recover.argtypes=[P,C.POINTER(C.c_uint8),C.POINTER(Rcp)]
 l.atlas_native_doc_route_create.argtypes=[C.POINTER(C.c_uint8),C.POINTER(Provider)];l.atlas_native_doc_route_create.restype=P
 l.atlas_native_doc_route_attach.argtypes=[P,P];l.atlas_native_doc_route_destroy.argtypes=[P];l.atlas_native_doc_route_destroy.restype=None
 l.atlas_native_doc_route_save.argtypes=[P,C.c_char_p,C.c_int,C.c_uint64,C.POINTER(Result)];l.atlas_native_doc_route_save.restype=C.c_uint16
 l.atlas_sup_doc_save.argtypes=[P,P,C.c_char_p,C.c_int,C.c_uint64,C.POINTER(Result)];l.atlas_sup_doc_save.restype=C.c_uint16
 l.atlas_native_doc_route_take.argtypes=[P,C.POINTER(P),C.POINTER(Seal),C.POINTER(C.c_uint32)];l.atlas_native_doc_route_take.restype=C.c_uint16
 l.atlas_native_doc_route_enable_jobs.argtypes=[P]
 l.atlas_native_doc_job_select.argtypes=[P,C.c_uint64,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint32,C.c_char_p,C.c_int];l.atlas_native_doc_job_select.restype=C.c_uint16
 l.atlas_native_doc_job_run.argtypes=[P,C.c_uint64,C.c_uint64];l.atlas_native_doc_job_run.restype=C.c_uint16
 l.atlas_native_doc_job_result.argtypes=[P,C.c_uint64,C.POINTER(Job)];l.atlas_native_doc_job_result.restype=C.c_uint16
 l.atlas_native_doc_job_ack.argtypes=[P,C.c_uint64]
 return l
def select(c,i=1,g=None,r=None,e=None,v=None,name=b'NEW.TXT',replace=0):
 return c.l.atlas_native_doc_job_select(c.route,i,C.byref(c.g if g is None else g),C.byref(c.r if r is None else r),c.ep if e is None else e,c.version if v is None else v,name,replace)
def run(c,i=1,now=2):return c.l.atlas_native_doc_job_run(c.route,i,now)
def result(c,i=1):
 j=Job();code=c.l.atlas_native_doc_job_result(c.route,i,C.byref(j));return code,j
def ack(c,i=1):return c.l.atlas_native_doc_job_ack(c.route,i)
def rebind(c):
 c.g.lease+=1;c.old=c.store.read();c.r=rcp(c.old.receipt);c.version+=1;c.now=4
 e=C.c_uint32();code=C.c_uint16();assert c.l.atlas_sup_bind(c.s,C.byref(c.g),C.byref(c.r),4,C.byref(e),C.byref(code))==OK;c.ep=e.value

def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);l=library(d)
  c=Case(l,d/'normal',jobs=True)
  try:
   assert select(c,i=0)==CODE['INPUT']
   assert select(c,g=Ingress(c.g.boot,c.g.lease,c.g.owner+1))==CODE['STALE_GRANT']
   wrong=rcp(c.old.receipt);wrong.digest[0]^=1;assert select(c,r=wrong)==CODE['STALE_GRANT']
   assert select(c,e=c.ep+1)==CODE['STALE_GRANT']
   assert select(c,v=0)==CODE['INPUT'];assert select(c,name=b'../HOST')==CODE['BAD_NAME']
   assert select(c,replace=2)==CODE['INPUT'];assert select(c)==0
   assert select(c,i=2,name=b'OTHER.TXT')==CODE['BUSY'];assert run(c,2)==CODE['STALE_TRANSACTION']
   assert result(c)[0]==CODE['INCOMPLETE'] and ack(c)!=OK
   assert run(c)==CODE['INCOMPLETE'];c.start(b'exact version',release_ack=False);c.observe_scope=3
   assert run(c)==CODE['INCOMPLETE'];c.ack();c.observe_scope=4
   assert run(c)==CODE['INCOMPLETE'];c.observe_scope=3
   cap=P();seal=Seal();ver=C.c_uint32(99);assert l.atlas_native_doc_route_take(c.route,C.byref(cap),C.byref(seal),C.byref(ver))==CODE['ACCESS'] and not cap and ver.value==99
   assert c.save(b'WRONG.TXT').code==CODE['ACCESS'];other=Result();assert l.atlas_sup_doc_save(c.s,c.route,b'WRONG.TXT',0,2,C.byref(other))==CODE['INCOMPLETE']
   assert c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
   assert run(c)==0;code,j=result(c);assert code==0 and j.id==1 and j.name==b'NEW.TXT' and j.version==c.version and j.epoch==c.ep and not j.replace
   assert j.ingress.lease==c.g.lease and pyr(j.prior)==c.old.receipt and j.result.outcome==OUT['COMMITTED'] and pyr(j.result.receipt)==c.store.read().receipt
   assert c.store.read().image==build_image({'OLD.TXT':b'a','NEW.TXT':b'exact version'})
   assert run(c)==CODE['TERMINAL'] and result(c,2)[0]==CODE['STALE_TRANSACTION'] and ack(c,2)!=OK
   assert bytes(result(c)[1])==bytes(j) and c.j.snapshot()['phase']==RESOLVED
   assert ack(c)==OK and c.j.snapshot()['phase']==CLEAR;assert result(c)[0]==CODE['STALE_TRANSACTION']
   rebind(c);assert select(c,i=1)==CODE['STALE_TRANSACTION'];assert select(c,i=2,name=b'NEW.TXT',replace=1)==0
   c.start(b'updated');c.observe_scope=3;assert run(c,2,5)==0;assert result(c,2)[1].replace==1;assert ack(c,2)==OK
   assert c.store.read().image==build_image({'OLD.TXT':b'a','NEW.TXT':b'updated'})
   print('PASS exact job pin, duplicate/wrong identity, ACK barrier, no legacy bypass, rebind high-water')
  finally:c.close()
  c=Case(l,d/'not-selected',jobs=True)
  try:
   c.data=b'no authority';c.status.phase=QUEUED;c.status.id=1;c.status.cpu_words=282;c.status.request=1;c.payload=frame(c.g,c.ep,1,1,len(c.data),0,c.data.ljust(512,b'\0'))
   assert l.atlas_sup_pump(c.s,1)==FAULT and c.store.read()==c.old and c.finish()==OK
   assert select(c)==CODE['STALE_GRANT'];print('PASS capture before trusted destination not admitted')
  finally:c.close()
  c=Case(l,d/'cancel-before-capture',jobs=True)
  try:
   assert select(c)==0 and c.finish()==OK;code,j=result(c)
   assert code==0 and j.result.code==CODE['STALE_GRANT'] and j.result.outcome==OUT['NONE'] and c.store.read()==c.old
   assert ack(c)==OK;print('PASS withdrawal before capture retains terminal until acknowledged')
  finally:c.close()
  c=Case(l,d/'wrong-version',jobs=True)
  try:
   assert select(c,v=2)==0;c.data=b'wrong';c.status.phase=QUEUED;c.status.id=1;c.status.cpu_words=282;c.status.request=1;c.payload=frame(c.g,c.ep,1,1,len(c.data),0,c.data.ljust(512,b'\0'))
   assert l.atlas_sup_pump(c.s,1)==FAULT;assert result(c)[1].result.code==CODE['STALE_GRANT'] and c.store.read()==c.old
   assert ack(c)==OK
   print('PASS wrong native version rejected before capture')
  finally:c.close()
  c=Case(l,d/'guest-fwr',jobs=True)
  try:
   assert select(c)==0;c.status.phase=QUEUED;c.status.id=1;c.status.cpu_words=282;c.status.request=1;c.payload=b'AFW1'+bytes(560)
   assert l.atlas_sup_pump(c.s,1)==FAULT;assert result(c)[1].result.code==CODE['STALE_GRANT'] and c.store.read()==c.old and ack(c)==OK
   print('PASS guest AFW1 excluded in job-only mode')
  finally:c.close()
  c=Case(l,d/'blocked',blocked=(3,),jobs=True)
  try:
   assert select(c)==0;c.start(b'Q');c.observe_scope=3;assert run(c)==CODE['BLOCKED_WRITE'];code,j=result(c)
   assert code==0 and (j.result.outcome,j.result.lba)==(OUT['UNCHANGED'],3) and c.store.read()==c.old
   assert ack(c)==OK
   print('PASS known error retained with sector')
  finally:c.close()
  hit=[]
  def hook(_,kind,phase,lba,attempt):
   if kind==0 and phase==PHASE['pointer-replaced'] and not hit:hit.append(True);return errno.EIO
   return 0
  c=Case(l,d/'unknown',hook=hook,jobs=True)
  try:
   assert select(c)==0;c.start(b'unknown');c.observe_scope=3;assert run(c)!=0;code,j=result(c)
   assert code==0 and hit and j.result.outcome==OUT['UNKNOWN'] and c.j.snapshot()['phase']==PENDING
   assert ack(c)==NEEDS and bytes(result(c)[1])==bytes(j) and run(c)==CODE['TERMINAL']
   k=C.c_uint8();rr=Rcp();assert l.atlas_sup_recover(c.s,C.byref(k),C.byref(rr))==OK and k.value==PROPOSED
   assert bytes(result(c)[1])==bytes(j) and ack(c)==OK and c.store.read().receipt.generation==1
   print('PASS unknown immutable until explicit recovery and drain; no replay')
  finally:c.close()
if __name__=='__main__':main()

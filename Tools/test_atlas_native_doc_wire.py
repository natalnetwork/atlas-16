"""Private ADC1 fixed-frame receiver, actual linked model and C FWR.
Native model transport/witness fixture only; no physical MMIO or raw pointer.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile,zlib
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_native_writer_gate import harness
from test_atlas_native_document_lease import drive,edit,snapshot,ack,scrubbed
from atlas_native_writer_identity import expected_image,PIN
from atlas_native_document_lease import VLO,VHI,FREEZE,LOW,HIGHWORD,MARK,POLLO,POLHI
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT
from test_atlas_native_doc_ingest import Record
from test_atlas_document_capture import Seal,bind
from test_atlas_file_rpc import ROOT,Rcp,Ingress,BOOT,LEASE,CODE,Adapter,build,load,rcp,GenerationStore,build_image,BEGIN,CHUNK,COMMIT,RELEASE
P=C.c_void_p
class Observed(C.Structure):_fields_=[('record',Record),('scope',C.c_uint8)]
Observe=C.CFUNCTYPE(C.c_int,P,C.POINTER(Observed))
class Provider(C.Structure):_fields_=[('context',P),('observe',Observe)]

def frame(g,epoch,version,flags,length,offset,payload,op=1,magic=b'ADC1'):
    assert len(payload)==512
    a=struct.pack('<4sBBHQIHHII16s512s',magic,1,op,flags,g.boot,epoch,g.owner,length,version,offset,b'\0'*16,payload)
    return a+struct.pack('<I',zlib.crc32(a))
def mod(a,index,val,crc=True):
    a=bytearray(a);a[index]^=val
    return bytes(a[:560])+struct.pack('<I',zlib.crc32(a[:560])) if crc else bytes(a)
def reply(a,g,epoch,version,flags,length,received,phase,digest,op,receipt):
    assert len(a)==124 and a[:4]==b'ADR1' and zlib.crc32(a[:120])==struct.unpack_from('<I',a,120)[0]
    got=struct.unpack('<4sBBHQIHBBIIIQI32s40sI',a)
    assert got==(b'ADR1',1,op,0,g.boot,epoch,g.owner,phase,flags,version,received,length,receipt.generation,receipt.sectors,digest,b'\0'*40,zlib.crc32(a[:120])),got

def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_native_doc_wire.c');a=p.parse_args()
 opts=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True,writer_identity_candidate=True,writer_capture_candidate=True)
 raw,_,labels,_,_=build_rom(profile_source(a.font,True),**opts);rom=struct.unpack('<90112H',raw)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);src=ROOT/'Software/tools';so=d/'wire.so';subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-I',str(src),str(src/'atlas_document_capture.c'),str(a.source),'-lcrypto','-o',str(so)],check=True)
  lib=bind(C.CDLL(str(so)));lib.atlas_doc_wire_open.argtypes=[C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.POINTER(C.c_uint8),C.POINTER(Provider),C.POINTER(P)];lib.atlas_doc_wire_open.restype=C.c_uint16
  lib.atlas_doc_wire_exchange.argtypes=[P,P,C.c_size_t,P,C.c_size_t];lib.atlas_doc_wire_exchange.restype=C.c_int
  lib.atlas_doc_wire_take.argtypes=[P,C.POINTER(P),C.POINTER(Seal),C.POINTER(C.c_uint32)];lib.atlas_doc_wire_take.restype=C.c_uint16
  lib.atlas_doc_wire_phase_get.argtypes=[P];lib.atlas_doc_wire_phase_get.restype=C.c_int
  lib.atlas_doc_wire_close.argtypes=[P];lib.atlas_doc_wire_close.restype=None
  st=GenerationStore.initialize(d/'volume',build_image({'A.TXT':b'old'}));pin=(C.c_uint8*32).from_buffer_copy(bytes.fromhex(PIN));checks=0
  def eq(actual,want):
   nonlocal checks
   assert actual==CODE[want],(actual,want);checks+=1
  class Native:
   def __init__(self):
    self.m=harness(expected_image(),rom,labels);self.observations=0;self.fault=None;self.fault_query=None;self.last_version=0
    @Observe
    def observe(_,o):
     m=self.m;self.observations+=1;r=o.contents.record;r.ingress=Ingress(BOOT,LEASE,m.ram[3610]);r.receipt=rcp(st.read().receipt);r.writer_digest[:]=hashlib.sha256(struct.pack('<1480H',*m.ram[14752:16232])).digest()
     r.version=m.ram[VLO]+(m.ram[VHI]<<16);r.active_mode=m.ram[2805];r.active_bank=m.ram[2806];r.marker=m.ram[MARK];r.frozen=m.ram[FREEZE];r.exclusive=int(m.ram[GATE_BUSY]==10 and m.ram[EVENT]==22)
     r.length=m.ram[3739];r.owner=m.ram[3740];r.mode=m.ram[3743];r.bank=m.ram[3744];r.scrubbed=int(not r.marker and not r.frozen and not any(m.ram[5500:6012]));scope=0
     if m.sel==5 and labels['DOC_LEASE_WAIT'][1]<=m.pc<labels['DOC_LEASE_ACK'][1]:scope=1
     if m.sel==5 and m.pc==labels['DOC_LEASE_SCRUBBED'][1]:scope=2
     if m.pc==labels['WRITER_GATE_DONE'][1] and m.d==1 and not r.exclusive:scope=3
     o.contents.scope=scope
     if self.fault and (self.fault_query is None or self.observations==self.fault_query):
      f=self.fault
      if f=='io':return 1
      if f=='owner':r.ingress.owner+=1
      if f=='lease':r.ingress.lease+=1
      if f=='receipt':r.receipt.digest[0]^=1
      if f=='writer':r.writer_digest[0]^=1
      if f=='scope':o.contents.scope=0
      if f=='version':r.version+=1
      if f=='lock':r.exclusive=0
      if f=='mode':r.active_mode=3
      if f=='scrub':r.scrubbed=0
      if f=='draining':o.contents.scope=4
      if f=='draining-no-gate':o.contents.scope=4;r.exclusive=0
      if f=='draining-bad':o.contents.scope=4;r.scrubbed=0
     return 0
    self.cb=observe;self.p=Provider(None,self.cb);self.g=Ingress(BOOT,LEASE,self.m.ram[3610]);self.r=rcp(st.read().receipt);self.ep=1
   def start(self,text):
    for key in text:edit(self.m,key)
    ver,data,_=snapshot(self.m);self.last_version=ver;self.length=self.m.ram[3739];self.flags=self.m.ram[3743]+4*self.m.ram[3744];self.data=data;return data[:self.length]
   def request(self,offset,op=1):return frame(self.g,self.ep,self.last_version,self.flags,self.length,offset,self.data[offset:offset+512] if op==1 else bytes(512),op)
   def scrub_native(self):
    ack(self.m,self.last_version);z,_=drive(self.m,None,('DOC_LEASE_SCRUBBED','WRITER_GATE_STOP','FAIL'));assert z=='DOC_LEASE_SCRUBBED';scrubbed(self.m)
   def delivered(self):
    z,_=drive(self.m,None,('WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'));assert z=='WRITER_GATE_DONE' and self.m.d==1
  def opening(n):
   h=P();eq(lib.atlas_doc_wire_open(C.byref(n.g),C.byref(n.r),n.ep,pin,C.byref(n.p),C.byref(h)),'OK');assert h;return h
  def exch(h,req,ok=True):
   nonlocal checks
   out=C.create_string_buffer(b'X'*124,124);r=lib.atlas_doc_wire_exchange(h,req,len(req),out,124);assert (r==0)==ok,(r,ok);checks+=1
   if not ok:assert bytes(out)==b'X'*124 and lib.atlas_doc_wire_phase_get(h)==4
   return bytes(out)
  def take(h,want):
   cap=P();meta=Seal();meta.snapshot=99;ver=C.c_uint32(99);eq(lib.atlas_doc_wire_take(h,C.byref(cap),C.byref(meta),C.byref(ver)),want)
   if want!='OK':assert not cap and meta.snapshot==99 and ver.value==99
   return cap,meta,ver.value
  def read_capture(c,s,n):
   data=b''
   for off in range(0,s.length,512):
    count=min(512,s.length-off);buf=C.create_string_buffer(count);eq(lib.atlas_doc_capture_read(c,C.byref(n.g),C.byref(n.r),s.snapshot,off,buf,count),'OK');data+=bytes(buf)
   return data
  n=Native();h=opening(n);caps=[]
  try:
   for addition,want in ((b'Atlas16',b'Atlas16'),(b'\nCapture!',b'Atlas16\nCapture!')):
    assert n.start(addition)==want;ver=n.last_version;digest=hashlib.sha256(want).digest()
    reply(exch(h,n.request(0)),n.g,n.ep,ver,n.flags,n.length,512,1,bytes(32),1,n.r)
    take(h,'INCOMPLETE')
    reply(exch(h,n.request(512)),n.g,n.ep,ver,n.flags,n.length,1024,2,digest,1,n.r)
    take(h,'INCOMPLETE');n.scrub_native()
    reply(exch(h,n.request(1024,2)),n.g,n.ep,ver,n.flags,n.length,1024,3,digest,2,n.r)
    take(h,'INCOMPLETE');n.fault='draining';take(h,'INCOMPLETE');n.fault='draining-no-gate';take(h,'INCOMPLETE');n.fault=None;n.delivered();cap,seal,cv=take(h,'OK');caps.append((cap,seal));assert cv==ver and read_capture(cap,seal,n)==want and bytes(seal.digest)==digest
   assert read_capture(*caps[0],n)==b'Atlas16'
   # Existing real C FWR path remains responsible for actual file effect.
   cap,seal=caps[-1];payload=read_capture(cap,seal,n);rpc=d/'rpc.so';build(rpc);adapter=Adapter(load(rpc),st);adapter.ingress.owner=n.g.owner
   try:
    assert adapter.bind()=='OK';b=adapter.call(BEGIN,name=b'WRITER.TXT',offset=seal.length,payload=bytes(seal.digest));assert b['code']=='OK'
    for i in range(0,len(payload),512):assert adapter.call(CHUNK,txid=b['txid'],offset=i,payload=payload[i:i+512])['code']=='OK'
    assert adapter.call(COMMIT,txid=b['txid'])['outcome']=='COMMITTED';assert adapter.call(RELEASE,txid=b['txid'])['code']=='OK';assert st.read().image==build_image({'A.TXT':b'old','WRITER.TXT':b'Atlas16\nCapture!'})
   finally:adapter.close()
  finally:
   for c,_ in caps:lib.atlas_doc_capture_close(c)
   lib.atlas_doc_wire_close(h)
  # A draining value with mismatched scrub proof must revoke, never wait
  # or deliver merely because the mailbox had previously ACKed.
  n=Native();h=opening(n)
  try:
   n.start(b'Drain');exch(h,n.request(0));exch(h,n.request(512));n.scrub_native();exch(h,n.request(1024,2))
   n.fault='draining-bad';take(h,'STALE_GRANT')
  finally:lib.atlas_doc_wire_close(h)
  # Negative frames and independent witness changes. Reopen with actual
  # model data from each separately established native source.
  for fault in ('magic','crc','epoch','boot','owner','version','flags','length','reserved','offset','pad','ascii','duplicate','skip','release-early','owner-witness','lease-witness','receipt-witness','writer-witness','scope-witness','version-witness','lock-witness','mode-witness','io-witness','mid-block','release-not-scrubbed','release-wrong-scope'):
   n=Native();h=opening(n)
   try:
    n.start(b'X');req=n.request(0)
    edits={'magic':(0,1),'crc':(560,1),'epoch':(16,1),'boot':(8,1),'owner':(20,1),'version':(24,1),'flags':(6,1),'length':(22,1),'reserved':(32,1),'offset':(28,1),'pad':(49,1),'ascii':(48,0x80)}
    if fault in edits:
     i,v=edits[fault];req=mod(req,i,v,fault!='crc')
    elif fault=='duplicate':exch(h,req)
    elif fault=='skip':req=n.request(512)
    elif fault=='release-early':req=n.request(1024,2)
    elif fault=='mid-block':n.fault='version';n.fault_query=2
    elif fault in ('release-not-scrubbed','release-wrong-scope'):
     exch(h,req);exch(h,n.request(512));req=n.request(1024,2)
     if fault=='release-not-scrubbed':n.scrub_native();n.fault='scrub'
    else:n.fault=fault.removesuffix('-witness')
    exch(h,req,False);take(h,'STALE_GRANT');exch(h,n.request(0),False)
   finally:lib.atlas_doc_wire_close(h)
  print('PASS',checks,'typed ADC1/ADR1 results; two actual native versions, 27 fault cases, exact synthetic FWR volume;',hashlib.sha256(raw).hexdigest())
if __name__=='__main__':main()

"""ADW1 real window/CDC+C client fixture for actual linked native sender.
The native witness inputs here are model observations, not the physical
retired-PC monitor. Its actual trace integration is a separate RTL test.
"""
import ctypes as C,hashlib,struct
from test_atlas_native_doc_witness_client import Window,Io,READ,WRITE,CODE,ROM
from test_atlas_native_doc_wire import Provider
from test_atlas_file_rpc import Ingress,Rcp
from test_atlas_file_supervisor import Transport
from atlas_native_writer_identity import PIN
from atlas_native_document_lease import VLO,VHI,FREEZE,MARK
from atlas_native_document_sender import OP
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT
P=C.c_void_p
class ModelWitness:
 def __init__(self,c,lib,cmd,raw,labels):
  self.c=c;self.lib=lib;self.labels=labels;self.digest=hashlib.sha256(raw).digest()
  self.w=Window(cmd);self.delivered=None;self.queries=[];self.error=None
  lib.atlas_doc_witness_client_create.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint];lib.atlas_doc_witness_client_create.restype=P
  lib.atlas_doc_witness_client_provider.argtypes=[P,C.POINTER(Provider)];lib.atlas_doc_witness_client_provider.restype=C.c_int
  lib.atlas_doc_witness_client_destroy.argtypes=[P];lib.atlas_doc_witness_client_destroy.restype=None
  @READ
  def read(_,off,out):
   try:
    if off==0:self.sync()
    if c.name=='witness-read-loss' and off==8 and len(self.queries)==3:return -1
    if c.name=='witness-drain-loss' and off==8 and len(self.queries)==7:return -1
    out[0]=self.w.op(0,off)[0];return 0
   except Exception as e:self.error=e;return -1
  @WRITE
  def write(_,off,v):
   try:
    if off==2:self.queries.append(v)
    self.w.op(1,off,v);return 0
   except Exception as e:self.error=e;return -1
  @CODE
  def code(_,rom,writer):
   try:
    m=c.m
    return int(bytes(rom[:32])==self.digest==bytes.fromhex(ROM) and
      bytes(writer[:32])==hashlib.sha256(struct.pack('<1480H',*m.ram[14752:16232])).digest()==bytes.fromhex(PIN) and c.c.a.enabled)
   except Exception as e:self.error=e;return 0
  self.io=Io(None,read,write,code)
  self.client=lib.atlas_doc_witness_client_create(C.byref(self.io),C.byref(c.c.a.transport),C.byref(c.g),C.byref(c.r),256);assert self.client
  self.provider=Provider();assert lib.atlas_doc_witness_client_provider(self.client,C.byref(self.provider))==0
 def sync(self):
  c=self.c;m=c.m;r=c.actual_rtl(10);owner=m.ram[3610];g=Ingress(r['boot'],r['lease'],r['owner'])
  self.w.set_context(g,r['id']);self.w.op(5,1+(int(c.c.a.enabled)<<1)+(int(c.c.a.enabled)<<2)+(r['armed']<<3)+(int(r['state']==6)<<4))
  ver=m.ram[VLO]+(m.ram[VHI]<<16);mode=m.ram[2805];bank=m.ram[2806];exclusive=int(m.ram[GATE_BUSY]==10 and m.ram[EVENT]==22)
  marker=m.ram[MARK];frozen=m.ram[FREEZE];scrub=int(not marker and not frozen and not any(m.ram[5500:6012]));scope=0
  if m.sel==5 and self.labels['DOCW_TRANSPORT_BEGIN'][1]<=m.pc<self.labels['DOCW_TRANSPORT_END'][1]:scope=1 if m.ram[OP]==1 else 2 if m.ram[OP]==2 else 0
  if m.sel==5 and m.pc==self.labels['DOCW_POST_SCRUB'][1] and r['state']==0 and scrub:scope=4
  if self.delivered==(owner,ver,mode,bank,r['id']) and r['state']==0 and not exclusive and scrub:scope=3
  a=scope+(r['state']<<3)+(marker<<6)+(frozen<<7)+(exclusive<<8)+(scrub<<9)+(mode<<16)+(bank<<32)+(owner<<48)
  b=ver+((r['id'] if scope==3 else 0)<<32)
  fields=m.ram[3740]+(m.ram[3743]<<16)+(m.ram[3744]<<32)+(m.ram[3739]<<48)
  self.w.op(4,a,b,fields,r['id'] if scope else 0)
 def retire_delivery(self):
  m=self.c.m;r=self.c.actual_rtl(10);assert m.pc==self.labels['WRITER_GATE_DONE'][1] and m.d==1 and r['state']==0
  m.step(m.rom[m.pc]);m.steps+=1
  self.delivered=(m.ram[3610],m.ram[VLO]+(m.ram[VHI]<<16),m.ram[2805],m.ram[2806],r['id'])
 def close(self):
  self.lib.atlas_doc_witness_client_destroy(self.client);self.w.close();assert self.error is None,self.error
  assert self.queries==list(range(1,len(self.queries)+1)),self.queries

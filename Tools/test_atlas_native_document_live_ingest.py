"""Live linked native cold gate <-> actual C ingest <-> actual FWR.
Model provider reads the exact native slot and drives actual native release.
Boot/lease/mount authority and transport are fixtures; no device mapping.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_native_writer_gate import harness
from test_atlas_native_document_lease import drive,edit,snapshot,ack,scrubbed
from atlas_native_writer_identity import expected_image,PIN
from atlas_native_document_lease import VLO,VHI,ACK,FREEZE,LOW,HIGHWORD,MARK,POLLO,POLHI
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT
from test_atlas_native_doc_ingest import Record,Inspect,Read,Drop,Provider
from test_atlas_document_capture import Seal,bind
from test_atlas_file_rpc import ROOT,Rcp,Ingress,BOOT,LEASE,CODE,Adapter,build,load,rcp,GenerationStore,build_image,BEGIN,CHUNK,COMMIT,RELEASE
P=C.c_void_p

def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);a=p.parse_args()
 opts=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True,writer_identity_candidate=True,writer_capture_candidate=True)
 raw,_,labels,_,_=build_rom(profile_source(a.font,True),**opts);rom=struct.unpack('<90112H',raw)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);src=ROOT/'Software/tools';so=d/'native.so';subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-I',str(src),str(src/'atlas_document_capture.c'),str(src/'atlas_native_doc_ingest.c'),'-lcrypto','-o',str(so)],check=True)
  lib=bind(C.CDLL(str(so)));lib.atlas_native_doc_ingest_open.argtypes=[C.POINTER(Ingress),C.POINTER(Rcp),C.POINTER(C.c_uint8),C.POINTER(Provider),C.POINTER(P)];lib.atlas_native_doc_ingest_open.restype=C.c_uint16
  lib.atlas_native_doc_ingest_take.argtypes=[P,C.POINTER(P),C.POINTER(Seal),C.POINTER(C.c_uint32)];lib.atlas_native_doc_ingest_take.restype=C.c_uint16
  lib.atlas_native_doc_ingest_close.argtypes=[P];lib.atlas_native_doc_ingest_close.restype=None
  st=GenerationStore.initialize(d/'volume',build_image({'A.TXT':b'old'}));prior=rcp(st.read().receipt);pin=(C.c_uint8*32).from_buffer_copy(bytes.fromhex(PIN));checks=0
  def eq(actual,want):
   nonlocal checks
   assert actual==CODE[want],(actual,want);checks+=1
  class Native:
   def __init__(self):
    self.m=harness(expected_image(),rom,labels);self.released=False;self.reads=0;self.releases=0;self.inspect_count=0;self.fault=False
    @Inspect
    def inspect(_,out):
     m=self.m;self.inspect_count+=1;r=out.contents;r.ingress=Ingress(BOOT,LEASE,m.ram[3610]);r.receipt=rcp(st.read().receipt)
     r.writer_digest[:]=hashlib.sha256(struct.pack('<1480H',*m.ram[14752:16232])).digest()
     r.version=m.ram[VLO]+(m.ram[VHI]<<16);r.active_mode=m.ram[2805];r.active_bank=m.ram[2806]
     r.marker=m.ram[MARK];r.frozen=m.ram[FREEZE];r.exclusive=int(m.ram[GATE_BUSY]==10 and m.ram[EVENT]==22 and m.sel==5 and labels['DOC_LEASE_WAIT'][1]<=m.pc<labels['DOC_LEASE_ACK'][1]);r.scrubbed=int(self.released and not any(m.ram[5500:6012]) and not m.ram[MARK] and not m.ram[FREEZE]);r.length=m.ram[3739];r.owner=m.ram[3740];r.mode=m.ram[3743];r.bank=m.ram[3744];return 0
    @Read
    def read(_,version,offset,count,out):
     m=self.m
     if version!=m.ram[LOW]+(m.ram[HIGHWORD]<<16) or offset not in (0,256) or count!=256 or m.ram[MARK]!=1 or m.ram[GATE_BUSY]!=10 or m.sel!=5:return 1
     for i in range(count):out[i]=m.ram[5500+offset+i]
     self.reads+=1
     # Advance actual native busy loop while host handles this block.
     for _ in range(63):m.step(m.rom[m.pc+8192*m.sel]);assert m.sel==5 and m.ram[MARK]==1
     if self.fault and self.reads==1:m.ram[2805]=2
     return 0
    @Drop
    def drop(_,version):
     m=self.m;self.releases+=1
     if version!=m.ram[LOW]+(m.ram[HIGHWORD]<<16) or m.ram[MARK]!=1:return 1
     ack(m,version);ret,_=drive(m,None,('WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'))
     if ret!='WRITER_GATE_DONE' or m.d!=1:return 1
     scrubbed(m);self.released=True;return 0
    self.callbacks=(inspect,read,drop);self.p=Provider(None,*self.callbacks)
   def start(self,text):
    self.released=False;self.reads=0;self.releases=0
    for key in text:edit(self.m,key)
    v,_,_=snapshot(self.m);return v
  def opening(n):
   h=P();g=Ingress(BOOT,LEASE,n.m.ram[3610]);r=rcp(st.read().receipt);eq(lib.atlas_native_doc_ingest_open(C.byref(g),C.byref(r),pin,C.byref(n.p),C.byref(h)),'OK');return h,g,r
  def take(h,want):
   o=P();s=Seal();s.snapshot=99;v=C.c_uint32(99);eq(lib.atlas_native_doc_ingest_take(h,C.byref(o),C.byref(s),C.byref(v)),want)
   if want!='OK':assert not o and s.snapshot==99 and v.value==99
   return o,s,v.value
  def data(cap,seal,g,r):
   out=bytearray()
   for off in range(0,seal.length,512):
    n=min(512,seal.length-off);b=C.create_string_buffer(n);eq(lib.atlas_doc_capture_read(cap,C.byref(g),C.byref(r),seal.snapshot,off,b,n),'OK');out+=bytes(b)
   return bytes(out)
  n=Native();h,g,r=opening(n);caps=[]
  try:
   for additions,expected in ((b'Atlas16',b'Atlas16'),(b'\nLive!',b'Atlas16\nLive!')):
    ver=n.start(additions);cap,seal,cv=take(h,'OK');caps.append((cap,seal));assert cv==ver and n.reads==2 and n.releases==1 and n.released and data(cap,seal,g,r)==expected and bytes(seal.digest)==hashlib.sha256(expected).digest()
   # First captured document is independent of subsequent native edits.
   assert data(*caps[0],g,r)==b'Atlas16'
   cap,seal=caps[-1];payload=data(cap,seal,g,r)
   rpc=d/'rpc.so';build(rpc);adapter=Adapter(load(rpc),st);adapter.ingress.owner=g.owner
   try:
    assert adapter.bind()=='OK';b=adapter.call(BEGIN,name=b'WRITER.TXT',offset=seal.length,payload=bytes(seal.digest));assert b['code']=='OK'
    for i in range(0,len(payload),512):assert adapter.call(CHUNK,txid=b['txid'],offset=i,payload=payload[i:i+512])['code']=='OK'
    assert adapter.call(COMMIT,txid=b['txid'])['outcome']=='COMMITTED';assert adapter.call(RELEASE,txid=b['txid'])['code']=='OK'
    assert st.read().image==build_image({'A.TXT':b'old','WRITER.TXT':b'Atlas16\nLive!'})
   finally:adapter.close()
   new=rcp(st.read().receipt);v=C.create_string_buffer(1);eq(lib.atlas_doc_capture_read(cap,C.byref(g),C.byref(new),seal.snapshot,0,v,1),'STALE_GENERATION')
   print('PASS two live native versions -> C capture -> FWR exact committed synthetic volume; native source scrubbed',flush=True)
  finally:
   for cap,_ in caps:lib.atlas_doc_capture_close(cap)
   lib.atlas_native_doc_ingest_close(h)
  n=Native();h,g,r=opening(n)
  try:
   n.start(b'fault');n.fault=True;take(h,'STALE_TRANSACTION');assert n.releases==0 and n.m.ram[MARK]==1 and n.m.ram[GATE_BUSY]==10
   # Host refused to acknowledge an incoherent source. Native bounded
   # timeout handles retirement, rather than a blind release or edit.
   n.m.ram[POLLO]=65535;n.m.ram[POLHI]=255;ret,_=drive(n.m,None,('WRITER_GATE_STOP','WRITER_GATE_DONE','FAIL'));assert ret=='WRITER_GATE_STOP';scrubbed(n.m);take(h,'STALE_GRANT')
   print('PASS live mode loss, HPS refusal, native timeout/scrub fail-stop',flush=True)
  finally:lib.atlas_native_doc_ingest_close(h)
  print('PASS',checks,'typed actual live model/C results; no physical HPS transport',hashlib.sha256(raw).hexdigest())
if __name__=='__main__':main()

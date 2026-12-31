"""Actual C supervisor and durable store over real RTL file mailbox,
with optional ADC1-only route. Native model generates real snapshot and
verifies actual scrub; transport ownership/board witness remain fixtures.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_native_writer_gate import harness
from test_atlas_native_document_lease import drive,edit,snapshot,ack,scrubbed
from atlas_native_writer_identity import expected_image,PIN
from atlas_native_document_lease import VLO,VHI,FREEZE,MARK
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT
from test_atlas_native_doc_wire import Observe,Provider,frame,reply
from test_atlas_document_capture import Seal,bind
from test_atlas_file_rpc import ROOT,Rcp,Ingress,CODE,rcp,decode,req,md,BEGIN,CHUNK,COMMIT,RELEASE,build_image
from test_atlas_file_supervisor import Scenario,Adapter as SupAdapter,Backend,Transport,OK,WAIT,FAULT,DENIED
from test_atlas_file_transport import RTL,IDLE
from test_atlas_file_store import load
P=C.c_void_p

def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--sup-source',type=Path);a=p.parse_args()
 opts=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True,writer_identity_candidate=True,writer_capture_candidate=True)
 raw,_,labels,_,_=build_rom(profile_source(a.font,True),**opts);rom=struct.unpack('<90112H',raw)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);src=ROOT/'Software/tools';so=d/'route.so';subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-pthread','-I',str(src),*[str(src/x) for x in ('atlas_file_journal.c','atlas_file_rpc.c','atlas_file_durable.c','atlas_file_store.c','atlas_document_capture.c','atlas_native_doc_wire.c','atlas_native_doc_route.c')],str(a.sup_source or src/'atlas_file_supervisor.c'),'-lcrypto','-o',str(so)],check=True)
  lib=bind(load(so));lib.atlas_sup_create.argtypes=[P,C.POINTER(Backend),C.POINTER(Transport),C.c_uint32];lib.atlas_sup_create.restype=P;lib.atlas_sup_destroy.argtypes=[P];lib.atlas_sup_destroy.restype=None
  lib.atlas_sup_bind.argtypes=[P,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint16)];lib.atlas_sup_pump.argtypes=[P,C.c_uint64];lib.atlas_sup_finish.argtypes=[P]
  for x in ('bind','pump','finish'):getattr(lib,'atlas_sup_'+x).restype=C.c_int
  lib.atlas_native_doc_route_create.argtypes=[C.POINTER(C.c_uint8),C.POINTER(Provider)];lib.atlas_native_doc_route_create.restype=P
  lib.atlas_native_doc_route_attach.argtypes=[P,P];lib.atlas_native_doc_route_attach.restype=C.c_int
  lib.atlas_native_doc_route_take.argtypes=[P,C.POINTER(P),C.POINTER(Seal),C.POINTER(C.c_uint32)];lib.atlas_native_doc_route_take.restype=C.c_uint16
  lib.atlas_native_doc_route_destroy.argtypes=[P];lib.atlas_native_doc_route_destroy.restype=None
  iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';exe=d/'rtl'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(hw/'atlas_file_transport.sv'),str(hw/'tb_atlas_file_transport_cosim.sv')],check=True)
  cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)];pin=(C.c_uint8*32).from_buffer_copy(bytes.fromhex(PIN));checks=0
  class Case:
   def __init__(self,name,enable=True):
    self.c=Scenario(lib,d/name,RTL(cmd));self.m=harness(expected_image(),rom,labels);self.route=None;self.fail_observe=False;self.draining=False
    # True native owner 8 matches the independent simulated HPS owner.
    self.g=Ingress(self.c.boot,1,self.m.ram[3610]);self.r=rcp(self.c.old.receipt);self.c.g=self.g;self.c.a.allow(self.g,self.c.old.receipt)
    @Observe
    def observe(_,o):
     m=self.m;r=o.contents.record;r.ingress=Ingress(self.g.boot,self.g.lease,m.ram[3610]);r.receipt=rcp(self.c.store.read().receipt);r.writer_digest[:]=hashlib.sha256(struct.pack('<1480H',*m.ram[14752:16232])).digest()
     r.version=m.ram[VLO]+(m.ram[VHI]<<16);r.active_mode=m.ram[2805];r.active_bank=m.ram[2806];r.marker=m.ram[MARK];r.frozen=m.ram[FREEZE];r.exclusive=int(m.ram[GATE_BUSY]==10 and m.ram[EVENT]==22)
     r.length=m.ram[3739];r.owner=m.ram[3740];r.mode=m.ram[3743];r.bank=m.ram[3744];r.scrubbed=int(not r.marker and not r.frozen and not any(m.ram[5500:6012]));scope=0
     if m.sel==5 and labels['DOC_LEASE_WAIT'][1]<=m.pc<labels['DOC_LEASE_ACK'][1]:scope=1
     if m.sel==5 and m.pc==labels['DOC_LEASE_SCRUBBED'][1]:scope=2
     if m.pc==labels['WRITER_GATE_DONE'][1] and m.d==1 and not r.exclusive:scope=3
     o.contents.scope=4 if self.draining else scope
     return int(self.fail_observe)
    self.cb=observe;self.p=Provider(None,self.cb)
    if enable:
     self.route=lib.atlas_native_doc_route_create(pin,C.byref(self.p));assert self.route and lib.atlas_native_doc_route_attach(self.route,self.c.s)==OK
    assert self.c.finish()==OK
    e=C.c_uint32();code=C.c_uint16();assert lib.atlas_sup_bind(self.c.s,C.byref(self.g),C.byref(self.r),0,C.byref(e),C.byref(code))==OK;self.ep=e.value
   def start(self,text=b'Atlas16'):
    for key in text:edit(self.m,key)
    self.version,self.data,_=snapshot(self.m,text);self.flags=self.m.ram[3743]+4*self.m.ram[3744];self.length=len(text)
   def packet(self,offset,op=1):return frame(self.g,self.ep,self.version,self.flags,self.length,offset,self.data[offset:offset+512] if op==1 else bytes(512),op)
   def submit(self,req,want=OK):
    nonlocal checks
    self.c.a.reads.clear();self.c.a.writes.clear();assert self.c.a.rtl.fill(req)['req'];assert self.c.pump()==want;checks+=1
    if want==OK:assert bytes(self.c.a.reads)==req;return bytes(self.c.a.writes)
    assert self.c.store.read()==self.c.old;return None
   def consume(self):
    got=b''.join(struct.pack('<H',self.c.a.rtl.op(3)['cdata']) for _ in range(62));assert got==self.c.a.writes and self.c.a.rtl.op(1,3)['state']==IDLE;return got
   def send(self,req):
    out=self.submit(req);assert self.consume()==out;return out
   def take(self,want):
    nonlocal checks
    c=P();s=Seal();s.snapshot=99;v=C.c_uint32(99);assert lib.atlas_native_doc_route_take(self.route,C.byref(c),C.byref(s),C.byref(v))==CODE[want];checks+=1
    if want!='OK':assert not c and s.snapshot==99 and v.value==99
    return c,s
   def scrub(self):ack(self.m,self.version);z,_=drive(self.m,None,('DOC_LEASE_SCRUBBED','WRITER_GATE_STOP','FAIL'));assert z=='DOC_LEASE_SCRUBBED';scrubbed(self.m)
   def done(self):z,_=drive(self.m,None,('WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'));assert z=='WRITER_GATE_DONE' and self.m.d==1
   def afw(self,op,**kw):return req(op,boot=self.g.boot,epoch=self.ep,owner=self.g.owner,**kw)
   def close(self):
    self.c.close()
    if self.route:lib.atlas_native_doc_route_destroy(self.route)
  c=Case('normal')
  try:
   text=b'Atlas16 transport';c.start(text);dig=md(text)
   reply(c.send(c.packet(0)),c.g,c.ep,c.version,c.flags,c.length,512,1,bytes(32),1,c.r)
   reply(c.send(c.packet(512)),c.g,c.ep,c.version,c.flags,c.length,1024,2,dig,1,c.r)
   c.take('INCOMPLETE');c.scrub();out=c.submit(c.packet(1024,2));reply(out,c.g,c.ep,c.version,c.flags,c.length,1024,3,dig,2,c.r)
   # Even a faked native delivered record cannot bypass real transport ACK.
   c.done();c.take('INCOMPLETE');assert c.consume()==out
   cap,seal=c.take('OK');buf=C.create_string_buffer(seal.length);assert lib.atlas_doc_capture_read(cap,C.byref(c.g),C.byref(c.r),seal.snapshot,0,buf,seal.length)==0 and bytes(buf)==text;lib.atlas_doc_capture_close(cap)
   # Ordinary AFW1 still passes through real durable journal + C store.
   r=decode(c.send(c.afw(BEGIN,name=b'DOC.TXT',offset=len(text),payload=dig)));assert r['code']=='OK';tx=r['txid']
   assert decode(c.send(c.afw(CHUNK,txid=tx,payload=text)))['code']=='OK'
   assert decode(c.send(c.afw(COMMIT,txid=tx)))['outcome']=='COMMITTED'
   assert decode(c.send(c.afw(RELEASE,txid=tx)))['code']=='OK'
   assert c.c.store.read().image==build_image({'OLD.TXT':b'a','DOC.TXT':text});assert c.c.finish()==OK
   print('PASS native ADC1 via RTL mailbox, no take before real ACK, durable AFW1 exact synthetic SAVE',flush=True)
  finally:c.close()
  c=Case('draining')
  try:
   c.start(b'R');c.send(c.packet(0));c.send(c.packet(512));c.scrub();r=c.submit(c.packet(1024,2));assert c.consume()==r
   # Real mailbox ACK may precede the fixed native return; the explicit
   # independently observed transient state cannot mint a capture.
   c.draining=True;c.take('INCOMPLETE');c.draining=False;c.done();cap,seal=c.take('OK')
   lib.atlas_doc_capture_close(cap);assert c.c.store.read()==c.c.old and c.c.finish()==OK
   print('PASS true mailbox idle during native release draining is incomplete until return',flush=True)
  finally:c.close()
  c=Case('fwr-then-doc')
  try:
   assert decode(c.send(c.afw(BEGIN,name=b'OLD2.TXT',offset=1,payload=md(b'X'))))['code']=='OK';c.start(b'A');c.submit(c.packet(0),FAULT);c.take('STALE_GRANT');assert c.c.finish()==OK
   print('PASS capture rejected while FWR stage is live',flush=True)
  finally:c.close()
  c=Case('doc-then-fwr')
  try:
   c.start(b'B');c.send(c.packet(0));c.submit(c.afw(BEGIN,name=b'OTHER.TXT',offset=1,payload=md(b'Y')),FAULT);c.take('STALE_GRANT');assert c.c.finish()==OK
   print('PASS AFW1 denied while capture lease is live',flush=True)
  finally:c.close()
  c=Case('no-route',False)
  try:
   c.start(b'C');r=decode(c.send(c.packet(0)));assert r['code']=='BAD_FRAME' and c.c.store.read()==c.c.old;assert c.c.finish()==OK
   print('PASS existing non-capture supervisor does not recognize ADC1',flush=True)
  finally:c.close()
  c=Case('lost-release')
  try:
   c.start(b'D');c.send(c.packet(0));c.send(c.packet(512));c.scrub()
   # Transport publication accepted but result lost: supervisor must fence
   # and discard sealed bytes; no file effect or retry.
   def cut(a,act,s):
    if act==6:return -1
   c.c.a.fault=cut;c.submit(c.packet(1024,2),FAULT);c.c.a.fault=None;c.take('STALE_GRANT');assert c.c.finish()==OK
   print('PASS lost release publication revokes capture',flush=True)
  finally:c.close()
  c=Case('lost-delivery-snapshot')
  try:
   c.start(b'E');c.send(c.packet(0));c.send(c.packet(512));c.scrub();c.send(c.packet(1024,2));c.done()
   # Uncertain readback of transport delivery must fence, not allow retry.
   def snapshot_cut(a,act,s):
    if act==0:return -1
   c.c.a.fault=snapshot_cut;c.take('STALE_GRANT');c.c.a.fault=None;c.take('STALE_GRANT');assert c.c.finish()==OK
   print('PASS uncertain delivery readback revokes, no file effect',flush=True)
  finally:c.close()
  print('PASS',checks,'real mailbox supervisor results; 7 cases, physical witness fixture',hashlib.sha256(raw).hexdigest())
if __name__=='__main__':main()

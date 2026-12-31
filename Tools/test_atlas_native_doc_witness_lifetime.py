"""Managed ADW1 client across real RTL grant changes without a reset.
Independent reset identity/withdrawal and mailbox state are explicit
fixtures; both drain outputs are the actual RTL model signals."""
import argparse,ctypes as C,subprocess,tempfile
from pathlib import Path
from test_atlas_native_doc_witness_client import Window,Io,READ,WRITE,CODE,ROM,P
from test_atlas_file_rpc import ROOT,Rcp,Ingress,BOOT,LEASE,rcp,GenerationStore,build_image
from test_atlas_file_supervisor import Transport,Status,STEP,LIVE
from test_atlas_native_doc_wire import Provider,Observed
from atlas_native_writer_identity import PIN
class Life(C.Structure):
 _fields_=[('reset_generation',C.c_uint64),('host_drained',C.c_uint8),('cpu_drained',C.c_uint8),('withdrawn',C.c_uint8),('fresh_reset',C.c_uint8)]
PROOF=C.CFUNCTYPE(C.c_int,P,C.POINTER(Life))
class Lifetime(C.Structure):_fields_=[('context',P),('observe',PROOF)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--source',type=Path);a=p.parse_args();iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);src=ROOT/'Software/tools';so=d/'client.so';subprocess.run(['cc','-O2','-Wall','-Wextra','-Werror','-pedantic','-std=c11','-shared','-fPIC','-I',str(src),str(a.source or src/'atlas_native_doc_witness_client.c'),str(src/'atlas_document_capture.c'),'-lcrypto','-o',str(so)],check=True)
  l=C.CDLL(str(so));l.atlas_doc_witness_client_create_managed.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(Lifetime),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint];l.atlas_doc_witness_client_create_managed.restype=P
  l.atlas_doc_witness_client_rebind.argtypes=[P,C.POINTER(Ingress),C.POINTER(Rcp)];l.atlas_doc_witness_client_rebind.restype=C.c_int
  l.atlas_doc_witness_client_provider.argtypes=[P,C.POINTER(Provider)];l.atlas_doc_witness_client_provider.restype=C.c_int;l.atlas_doc_witness_client_destroy.argtypes=[P]
  exe=d/'rtl';subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_native_doc_witness_window_cosim','-o',str(exe),*[str(hw/x) for x in ('atlas_ne2000_cdc_mailbox.sv','atlas_native_doc_witness_cdc.sv','atlas_native_doc_witness_window.sv','tb_atlas_native_doc_witness_window_cosim.sv')]],check=True)
  cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)];store=GenerationStore.initialize(d/'store',build_image({'OLD.TXT':b'a'}));receipt=rcp(store.read().receipt)
  class Case:
   def __init__(self):
    self.w=Window(cmd);self.g=Ingress(BOOT,LEASE,8);self.receipt=receipt;self.id=9;self.state=3;self.version=7;self.withdrawn=True;self.fresh=True;self.resetgen=42;self.fail=None;self.proofs=0;self.wrs=[];self.errors=[];self.client=None
    self.w.op(5,1);self.w.op(7,32)
    @READ
    def read(_,off,out):out[0]=self.w.op(0,off)[0];return 0
    @WRITE
    def write(_,off,v):
     self.wrs.append((off,v));self.w.op(1,off,v)
     if off==2:self.fresh=False
     if off==15 and self.fail=='reset-after-ack':self.resetgen+=1
     return -1 if self.fail=='go-loss' and off==2 else 0
    @CODE
    def code(_,rom,writer):return int(bytes(rom[:32]).hex()==ROM and bytes(writer[:32]).hex()==PIN)
    @STEP
    def step(_,act,g,id,word,out):
     if act!=0:return -1
     st=out.contents;st.tag=self.g;st.id=self.id;st.armed=1;st.phase=self.state;st.cpu_words=st.host_words=282 if self.state==3 else 0
     return 0
    @LIVE
    def live(_,g,r):return int(not self.withdrawn and bytes(g.contents)==bytes(self.g) and bytes(r.contents)==bytes(self.receipt))
    @PROOF
    def proof(_,out):
     self.proofs+=1;_,hd,cd=self.w.op(7,2);o=out.contents;o.reset_generation=self.resetgen;o.host_drained=hd;o.cpu_drained=cd;o.withdrawn=int(self.withdrawn);o.fresh_reset=int(self.fresh)
     if self.fail=='not-drained':o.cpu_drained=0
     if self.fail=='torn-reset' and self.proofs%2==0:o.reset_generation+=1
     return -1 if self.fail=='proof-loss' else 0
    self.callbacks=(read,write,code,step,live,proof);self.io=Io(None,read,write,code);self.transport=Transport(None,step,live);self.life=Lifetime(None,proof);self.provider=Provider()
   def create(self):
    self.client=l.atlas_doc_witness_client_create_managed(C.byref(self.io),C.byref(self.transport),C.byref(self.life),C.byref(self.g),C.byref(self.receipt),256)
    if self.client:assert l.atlas_doc_witness_client_provider(self.client,C.byref(self.provider))==0
    return bool(self.client)
   def active(self,scope=1):
    self.withdrawn=False;self.fresh=False;self.w.set_context(self.g,self.id);self.state=self.w.role(scope,self.id,owner=self.g.owner,version=self.version);self.w.op(5,15);self.w.op(7,20)
   def stop(self):self.withdrawn=True;self.w.op(5,1);self.w.op(7,32)
   def rebind(self,g):return l.atlas_doc_witness_client_rebind(self.client,C.byref(g),C.byref(self.receipt))
   def observe(self,want):
    o=Observed();C.memset(C.byref(o),0x5a,C.sizeof(o));before=bytes(o);r=self.provider.observe(self.provider.context,C.byref(o));assert (r==0)==want,(r,self.fail,self.wrs)
    if want:assert bytes(o.record.ingress)==bytes(self.g) and o.record.version==self.version
    else:assert bytes(o)==before
   def close(self):
    if self.client:l.atlas_doc_witness_client_destroy(self.client)
    self.w.close()
  c=Case()
  try:
   assert c.create();c.active();c.observe(True);g2=Ingress(BOOT,LEASE+1,9)
   assert c.rebind(g2)!=0 # active old grant, no drain
   c.stop();assert c.rebind(c.g)!=0 and c.rebind(Ingress(BOOT+1,1,9))!=0
   c.fail='not-drained';assert c.rebind(g2)!=0;c.fail=None
   assert c.rebind(g2)==0;c.g=g2;c.id=1;c.version=8;c.active();c.observe(True)
   assert [v for off,v in c.wrs if off==2]==[1,2]
   c.stop();g3=Ingress(BOOT,LEASE+2,10);assert c.rebind(g3)==0;c.g=g3;c.id=1;c.version=9;c.active();c.observe(True)
   assert [v for off,v in c.wrs if off==2]==[1,2,3] and [v for off,v in c.wrs if off==15]==[1,2,3]
   print('PASS actual ADW1 across three leases without hardware reset: GO and ACK 1,2,3')
  finally:c.close()
  c=Case()
  try:
   c.g.boot=0;assert not c.create() and not c.proofs and not c.wrs
   print('PASS invalid ingress before callback access')
  finally:c.close()
  for fault in ('not-drained','torn-reset','proof-loss','not-fresh'):
   c=Case()
   try:
    if fault=='not-fresh':c.fresh=False
    else:c.fail=fault
    assert not c.create() and not c.wrs;print('PASS initial proof rejected',fault)
   finally:c.close()
  c=Case()
  try:
   assert c.create();c.active();c.observe(True);c.stop();c.resetgen+=1
   g=Ingress(BOOT,LEASE+1,9);assert c.rebind(g)!=0;c.resetgen-=1;assert c.rebind(g)!=0;assert [v for off,v in c.wrs if off==2]==[1]
   print('PASS changed reset generation permanently invalidates old client')
  finally:c.close()
  c=Case()
  try:
   assert c.create();c.active();c.fail='go-loss';c.observe(False);c.stop();c.fail=None;assert c.rebind(Ingress(BOOT,LEASE+1,9))!=0
   assert [v for off,v in c.wrs if off==2]==[1];print('PASS ambiguous GO cannot be rebound or retried')
  finally:c.close()
  c=Case()
  try:
   assert c.create();g=Ingress(BOOT,LEASE+1,9);assert c.rebind(g)==0;c.g=g;c.active();c.observe(True);assert [v for off,v in c.wrs if off==2]==[1]
   print('PASS denied first activation consumes lease but not nonce')
  finally:c.close()
  c=Case()
  try:
   assert c.create();c.active();c.fail='reset-after-ack';c.observe(False);assert [v for off,v in c.wrs if off==2]==[1];c.fail=None;c.observe(False);assert len(c.wrs)==2
   print('PASS reset change after ACK hides sample and poisons old client')
  finally:c.close()
  c=Case()
  try:
   assert c.create();c.active();c.resetgen+=1;c.observe(False);assert not c.wrs;c.resetgen-=1;c.observe(False);assert not c.wrs
   print('PASS changed reset generation before query prevents all writes')
  finally:c.close()
if __name__=='__main__':main()

"""Actual relative ADW1 RTL/CDC and C trusted-provider access.
Context and independent AFSB status are fixtures in this first test;
no physical address or board access. Full provider/route composition
is exercised separately.
"""
import argparse,ctypes as C,subprocess,tempfile
from pathlib import Path
from test_atlas_file_rpc import ROOT,Rcp,Ingress,BOOT,LEASE,rcp,GenerationStore,build_image
from test_atlas_file_supervisor import Transport,Status,STEP,LIVE
from test_atlas_native_doc_wire import Provider,Observed
from atlas_native_writer_identity import PIN
P=C.c_void_p
READ=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.POINTER(C.c_uint32))
WRITE=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.c_uint32)
CODE=C.CFUNCTYPE(C.c_int,P,C.POINTER(C.c_uint8),C.POINTER(C.c_uint8))
class Io(C.Structure):_fields_=[('context',P),('read32',READ),('write32',WRITE),('code_live',CODE)]
ROM='e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7'
class Window:
 def __init__(self,cmd):
  self.p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,text=True)
 def op(self,op,a=0,b=0,c=0,d=0):
  self.p.stdin.write(f'{op:x} {a:x} {b:x} {c:x} {d:x}\n');self.p.stdin.flush()
  line=self.p.stdout.readline();assert line.startswith('R '),(line,self.p.stderr.read())
  return tuple(int(k,16) for k in line.split()[1:])
 def set_context(self,g,id):
  self.op(2,g.boot,g.lease,g.owner,id);self.op(3,g.boot,g.lease,g.owner,id)
 def role(self,scope,id,owner=8,version=7,mode=1,bank=0,length=513,exclusive=None):
  state=3 if scope in (1,2) else 0;cap=scope==1
  if exclusive is None:exclusive=scope in (1,2,4)
  a=scope+(state<<3)+(int(cap)<<6)+(int(cap)<<7)+(int(exclusive)<<8)+(int(scope in (2,3,4))<<9)+(mode<<16)+(bank<<32)+(owner<<48)
  b=version+((id if scope==3 else 0)<<32)
  c=0 if not cap else owner+(mode<<16)+(bank<<32)+(length<<48)
  self.op(4,a,b,c,id)
  return state
 def close(self):
  self.p.stdin.close();out=self.p.stdout.read();err=self.p.stderr.read();self.p.wait(20);assert self.p.returncode==0,(out,err)
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--source',type=Path);p.add_argument('--clock-hz',type=int,choices=(45_000_000,50_000_000),default=50_000_000);p.add_argument('--hid-boot',action='store_true');p.add_argument('--experimental-coldclear',action='store_true');a=p.parse_args();assert not a.hid_boot or a.clock_hz==45_000_000;assert not a.experimental_coldclear or a.hid_boot and a.source is None
 from atlas_45mhz_profile import HID_BASE_PIN,HID_BOOT_PIN
 expected_rom=HID_BOOT_PIN if a.hid_boot else (ROM if a.clock_hz==50_000_000 else HID_BASE_PIN)
 if a.experimental_coldclear:
  from atlas_hid_coldclear_experiment import PIN as EXP_PIN,patch_test_c_pin
  expected_rom=EXP_PIN
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);src=ROOT/'Software/tools';so=d/'client.so'
  source=a.source or src/'atlas_native_doc_witness_client.c'
  if a.experimental_coldclear:
   copied=d/'atlas_native_doc_witness_client.c';copied.write_text(patch_test_c_pin(source.read_text()));source=copied
  subprocess.run(['cc',f'-DATLAS_SYSTEM_CLOCK_HZ={a.clock_hz}',f'-DATLAS_NATIVE_HID_BOOT={int(a.hid_boot)}','-O2','-Wall','-Wextra','-Werror','-pedantic','-std=c11','-shared','-fPIC','-I',str(src),str(source),str(src/'atlas_document_capture.c'),'-lcrypto','-o',str(so)],check=True)
  l=C.CDLL(str(so));l.atlas_doc_witness_client_create.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint];l.atlas_doc_witness_client_create.restype=P
  l.atlas_doc_witness_client_provider.argtypes=[P,C.POINTER(Provider)];l.atlas_doc_witness_client_provider.restype=C.c_int;l.atlas_doc_witness_client_destroy.argtypes=[P]
  exe=d/'rtl';subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_native_doc_witness_window_cosim','-o',str(exe),*[str(hw/x) for x in ('atlas_ne2000_cdc_mailbox.sv','atlas_native_doc_witness_cdc.sv','atlas_native_doc_witness_window.sv','tb_atlas_native_doc_witness_window_cosim.sv')]],check=True)
  cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]
  store=GenerationStore.initialize(d/'store',build_image({'OLD.TXT':b'a'}));receipt=rcp(store.read().receipt);g=Ingress(BOOT,LEASE,8);checks=0
  class Case:
   def __init__(self,fault=None):
    self.w=Window(cmd);self.id=9;self.state=self.w.role(1,self.id);self.w.set_context(g,self.id);self.fault=fault;self.rds=[];self.wrs=[];self.codes=0;self.snaps=0;self.lives=0
    @READ
    def read(_,off,out):
     self.rds.append(off)
     if self.fault=='read-fail' and off==7:return -1
     value=self.w.op(0,off)[0]
     if self.fault=='nonce' and off==3:value^=1
     if self.fault=='torn' and off==7 and self.rds.count(off)==2:value^=1
     if self.fault=='reserved' and off==14:value|=1<<31
     if self.fault=='wire-owner' and off==10:value^=1<<10
     if 4<=off<=14:
      bit=32*(off-4)
      def clear(first,n):
       return sum(1<<(i-bit) for i in range(first,first+n) if bit<=i<bit+32)
      if self.fault=='wire-version':value&=~clear(138,32)
      if self.fault=='wire-exclusive':value&=~clear(100,1)
      if self.fault=='wire-id':value^=clear(170,1)
      if self.fault=='wire-state':value&=~clear(0,3)
      if self.fault=='wire-scope':value|=clear(135,3)
      if self.fault=='wire-snapshot-owner':value^=clear(83,1)
      if self.fault=='wire-length':value|=clear(45,1)
      if self.fault=='wire-delivery':value^=clear(3,1)
      def field(old,first,n,v):
       mask=clear(first,n);insert=sum(((v>>(i-first))&1)<<(i-bit) for i in range(first,first+n) if bit<=i<bit+32)
       return (old&~mask)|insert
      if self.fault=='wire-both-owner':
       value=field(value,202,16,9);value=field(value,83,16,9)
      if self.fault=='wire-fake-delivered':
       for at,n,v in ((0,3,0),(3,32,self.id),(35,64,0),(99,4,1),(135,3,3)):
        value=field(value,at,n,v)
     if self.fault=='capability' and off==0:value^=1
     if self.fault=='drop-grant' and off==8 and self.rds.count(off)==1:self.w.op(5,13)
     out[0]=value;return 0
    @WRITE
    def write(_,off,value):
     self.wrs.append((off,value));self.w.op(1,off,value)
     if self.fault=='lost-go' and off==2:return -1
     if self.fault=='lost-ack' and off==15:return -1
     return 0
    @CODE
    def code(_,rom,writer):
     self.codes+=1;assert bytes(rom[:32]).hex()==expected_rom and bytes(writer[:32]).hex()==PIN
     observed_rom=(ROM if a.clock_hz==45_000_000 else '32f29bd55b1cd037c9b14248fd06665f5ac613c052350cffa9329d64f8c2d4f9') if self.fault=='other-clock-rom' else expected_rom
     if self.fault=='old-hid-boot-rom':observed_rom=HID_BASE_PIN
     if self.fault=='old-coldclear-rom':observed_rom=HID_BOOT_PIN
     return int(observed_rom==bytes(rom[:32]).hex() and self.fault!='code' and not(self.fault=='post-code' and self.codes>1))
    @STEP
    def step(_,act,gp,id,word,out):
     assert act==0;self.snaps+=1;st=out.contents;st.tag=Ingress(g.boot,g.lease,g.owner)
     st.id=self.id+(1 if self.fault=='post-id' and self.snaps>1 else 0);st.armed=1;st.phase=self.state
     st.cpu_words=st.host_words=282 if self.state==3 else 0
     if self.fault=='bad-count':st.host_words=281
     return 0
    @LIVE
    def live(_,gp,rp):
     self.lives+=1
     return int(bytes(gp.contents)==bytes(g) and bytes(rp.contents)==bytes(receipt) and not(self.fault=='post-live' and self.lives>1))
    self.io=Io(None,read,write,code);self.transport=Transport(None,step,live)
    self.client=l.atlas_doc_witness_client_create(C.byref(self.io),C.byref(self.transport),C.byref(g),C.byref(receipt),256);assert self.client
    self.provider=Provider();assert l.atlas_doc_witness_client_provider(self.client,C.byref(self.provider))==0
   def set_role(self,scope,id,**kw):
    self.id=id;self.w.set_context(g,id);self.state=self.w.role(scope,id,**kw)
   def observe(self,want,scope=0,version=7,length=513,mode=1,bank=0):
    nonlocal checks
    obs=Observed();C.memset(C.byref(obs),0x5a,C.sizeof(obs));before=bytes(obs)
    got=self.provider.observe(self.provider.context,C.byref(obs))
    assert (got==0)==want,(self.fault,got,self.rds,self.wrs)
    if want:
     r=obs.record;assert obs.scope==scope and bytes(r.ingress)==bytes(g) and bytes(r.receipt)==bytes(receipt) and bytes(r.writer_digest).hex()==PIN
     assert (r.version,r.active_mode,r.active_bank)==(version,mode,bank)
     assert (r.marker,r.frozen,r.scrubbed)==(int(scope==1),int(scope==1),int(scope in (2,3,4)))
     assert (r.owner,r.mode,r.bank,r.length)==((g.owner,mode,bank,length) if scope==1 else (0,0,0,0))
    else:assert bytes(obs)==before
    checks+=1
   def close(self):l.atlas_doc_witness_client_destroy(self.client);self.w.close()
  c=Case()
  try:
   c.observe(True,1);c.set_role(2,10,version=7);c.observe(True,2)
   c.set_role(4,10,version=7);c.observe(True,4);c.set_role(4,10,version=7,exclusive=False);c.observe(True,4)
   c.set_role(3,10,version=7);c.observe(True,3)
   c.set_role(1,11,version=8,mode=2,bank=1,length=1024);c.observe(True,1,8,1024,2,1)
   assert [v for off,v in c.wrs if off==2]==list(range(1,7)) and [v for off,v in c.wrs if off==15]==list(range(1,7))
   print('PASS actual ADW1/CDC typed coherent observations and nonreused nonce',flush=True)
  finally:c.close()
  for f in ('read-fail','nonce','torn','reserved','wire-owner','wire-both-owner','wire-fake-delivered','wire-version','wire-exclusive','wire-id','wire-state','wire-scope','wire-snapshot-owner','wire-length','wire-delivery','capability','drop-grant','lost-go','lost-ack','code','other-clock-rom','post-code','post-id','bad-count','post-live')+ (('old-hid-boot-rom',) if a.hid_boot else ())+(('old-coldclear-rom',) if a.experimental_coldclear else ()):
   c=Case(f)
   try:
    c.observe(False);r=len(c.rds);w=len(c.wrs);c.observe(False);assert (len(c.rds),len(c.wrs))==(r,w),(f,'poisoned client retried')
   finally:c.close()
  print('PASS',checks,f'typed actual witness client checks, {25+int(a.hid_boot)} fault classes fail closed, no retry')
if __name__=='__main__':main()

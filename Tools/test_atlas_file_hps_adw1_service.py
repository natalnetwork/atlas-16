"""Service owns the actual ADW1 C client over actual AFSB/AFGE/ADW1 RTL peers.
Native scope/code and coordinated reset identity remain explicit test fixtures.
Only disposable regular images. Faults never authorize real MMIO.
"""
import argparse,ctypes as C,struct,subprocess,tempfile,os
from pathlib import Path
from test_atlas_file_hps_doc_service import Case,bind_api,P
from test_atlas_file_hps_service import Config,load_service
from test_atlas_file_hps_link import OK,DENIED,FAULT,NEEDS,Ingress,Rcp,pyr
from test_atlas_native_doc_witness_client import Window,Io,READ,WRITE,CODE as CODE_CB,ROM
from test_atlas_native_doc_witness_lifetime import Life,Lifetime,PROOF
from atlas_native_writer_identity import PIN
from test_atlas_file_rpc import ROOT,build_image,CODE,OUT
from test_atlas_file_journal import CLEAR,RESOLVED
from test_atlas_file_hps_bulk_bridge import make_frame,IDLE

def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);l=bind_api(load_service(d/'lib.so'))
  api=l.atlas_file_hps_service_open_managed_doc_adw1
  api.argtypes=[C.POINTER(Config),C.POINTER(Io),C.POINTER(Lifetime),C.POINTER(P)];api.restype=C.c_int
  def rtl(top,names,enabled=True):
   exe=d/(top+str(enabled))
   subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',top,*(['-Ptb_file_hps_doc_service.WITNESS_SNAP=1'] if top=='tb_file_hps_doc_service' and enabled else []),'-o',str(exe),*[str(hw/x) for x in names]],check=True)
   return [str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]
  doc_sources=('atlas_ne2000_cdc_mailbox.sv','atlas_file_transport.sv','atlas_file_bulk_mover.sv','atlas_file_hps_bulk_bridge.sv','atlas_file_grant_echo.sv','atlas_file_grant_hps.sv','tb_file_hps_doc_service.sv')
  cmd=rtl('tb_file_hps_doc_service',doc_sources)
  legacy=rtl('tb_file_hps_doc_service',doc_sources,False)
  adw=rtl('tb_atlas_native_doc_witness_window_cosim',('atlas_ne2000_cdc_mailbox.sv','atlas_native_doc_witness_cdc.sv','atlas_native_doc_witness_window.sv','tb_atlas_native_doc_witness_window_cosim.sv'))
  class Native(Case):
   def __init__(self,root,*,startup_fault=None,enabled=True):
    self.w=Window(adw);self.w.op(5,1);self.w.op(7,32)
    self.adw_active=False;self.fresh=startup_fault!='not-fresh';self.resetgen=42;self.fail=startup_fault;self.writes=[];self.proofs=0;self.request_id=0
    @READ
    def read(_,off,out):
     try:
      # Capture actual relative AFSB state in the fixture; the C client
      # also independently snapshots actual AFSB before and after ADW1.
      if off==0 and self.adw_active:
       r=self.bus.op(10);assert r['id']==self.request_id and r['armed']
       self.w.set_context(self.g,self.request_id);self.w.role(self.scope,self.request_id,owner=self.g.owner,version=self.version,length=len(self.text));self.w.op(5,15);self.w.op(7,16)
      out[0]=self.w.op(0,off)[0]
      if not self.adw_active and self.fail=='cap-loss' and off==0:return -1
      if not self.adw_active and self.fail=='status-live' and off==1:out[0]|=32
      return 0
     except Exception as e:self.errors.append(e);return -1
    @WRITE
    def write(_,off,v):
     try:
      self.writes.append((off,v));self.w.op(1,off,v)
      return -1 if self.fail=='go-loss' and off==2 else 0
     except Exception as e:self.errors.append(e);return -1
    @CODE_CB
    def code(_,rom,writer):
     return int(bytes(rom[:32]).hex()==ROM and bytes(writer[:32]).hex()==PIN)
    @PROOF
    def life(_,out):
     try:
      self.proofs+=1
      # Joint withdrawal is independently observed in the test harness.
      # Use actual STOP/drain bits and actual ADW1 host + CPU outputs.
      af=self.bus.rd(1);ag=self.bus.op(12,1,0,15)['data']
      quiet=(af&0x1f4)==0x70 and (ag&0x7f4)==0x70
      if quiet and self.adw_active:
       self.bus.op(6,0);self.identity=None;self.adw_active=False;self.w.op(5,1);self.w.op(7,32)
      _,hd,cd=self.w.op(7,2)
      o=out.contents;o.reset_generation=self.resetgen;o.host_drained=hd;o.cpu_drained=cd;o.withdrawn=int(not self.adw_active);o.fresh_reset=int(self.fresh)
      if self.fail=='cpu-drain':o.cpu_drained=0
      if self.fail=='host-drain':o.host_drained=0
      if self.fail=='not-withdrawn':o.withdrawn=0
      return -1 if self.fail=='proof-loss' else 0
     except Exception as e:self.errors.append(e);return -1
    self.adw_callbacks=(read,write,code,life);self.adw_io=Io(None,read,write,code);self.life=Lifetime(None,life)
    def open_new(c):return api(C.byref(c.c),C.byref(self.adw_io),C.byref(self.life),C.byref(c.service))
    super().__init__(l,root,cmd if enabled else legacy,open_new,FAULT if startup_fault or not enabled else OK)
   def bind(self):
    super().bind();self.adw_active=True;self.fresh=False;self.request_id=self.bus.op(10)["id"];self.w.op(5,15);self.w.op(7,20)
   def send(self,p,ack=True):
    self.request_id=make_frame(self.bus,p);self.now+=1
    assert self.l.atlas_file_hps_service_pump(self.service,self.now)==OK
    raw=struct.pack('<62H',*(self.bus.op(4)['word'] for _ in range(62)))
    if ack:assert self.bus.op(2,3)['phase']==IDLE
    return raw
   def close(self):
    super().close();self.w.close()
  for f in ('not-fresh','cap-loss','status-live','cpu-drain','host-drain','not-withdrawn','proof-loss','missing-feature'):
   c=Native(d/('startup-'+f),startup_fault=f if f!='missing-feature' else None,enabled=f!='missing-feature')
   try:
    plan=P();assert l.atlas_file_hps_owner_prepare(c.service,7,C.byref(plan))==DENIED and not plan
    assert c.select()==CODE['STALE_GRANT'] and not c.writes and c.store.read()==c.old
    print('PASS startup denied before any ADW1 query',f,flush=True)
   finally:c.close()
  c=Native(d/'normal')
  try:
   c.bind();assert c.select()==0;c.capture(b'first');c.scope=3;assert c.run()==0
   assert c.j.snapshot()['phase']==RESOLVED and c.result()[1].result.outcome==OUT['COMMITTED']
   assert c.ack()==OK and c.j.snapshot()['phase']==CLEAR
   c.version=2;c.bind();assert c.g.lease==2 and c.select(i=2,name=b'NEXT.TXT',replace=1)==0
   c.capture(b'second');c.scope=3;assert c.run(2)==0 and c.ack(2)==OK
   go=[v for off,v in c.writes if off==2];ack=[v for off,v in c.writes if off==15]
   assert go==ack==list(range(1,len(go)+1)) and len(go)>=8,(go,ack)
   assert c.store.read().image==build_image({'OLD.TXT':b'a','NEXT.TXT':b'second'})
   print('PASS service-owned ADW1 client monotonic across two leases',go,flush=True)
  finally:c.close()
  for f in ('cpu-drain','host-drain','not-withdrawn','proof-loss','cap-loss','status-live'):
   c=Native(d/f)
   try:
    c.bind();assert c.select()==0;c.capture(b'retain');c.scope=3;assert c.run()==0
    _,job=c.result();c.fail=f
    assert c.ack()==FAULT and c.j.snapshot()['phase']==RESOLVED and bytes(c.result()[1])==bytes(job)
    assert l.atlas_file_hps_service_release_gate(c.service)==0
    c.fail=None;assert c.ack()==NEEDS and c.j.snapshot()['phase']==RESOLVED
    k=C.c_uint8();rr=Rcp();assert l.atlas_file_hps_service_recover(c.service,C.byref(k),C.byref(rr))==OK
    assert c.ack()==OK and c.j.snapshot()['phase']==CLEAR and c.store.read().receipt.generation==1
    print('PASS retained result and journal on missing ADW1 proof',f,flush=True)
   finally:c.close()
  c=Native(d/'go-loss')
  try:
   c.bind();assert c.select()==0;c.fail='go-loss';c.text=b'never save';c.scope=1
   from test_atlas_native_doc_wire import frame
   c.request_id=make_frame(c.bus,frame(c.g,c.ep,c.version,1,len(c.text),0,c.text.ljust(512,b'\0')))
   assert l.atlas_file_hps_service_pump(c.service,c.now+1)==FAULT
   assert c.store.read()==c.old and c.writes==[(2,1)]
   c.fail=None
   # The bridge cannot declare safe release until actual ADW1 quiet;
   # even if it eventually drains, the poisoned nonce is never reused.
   for _ in range(2):c.finish()
   assert c.writes==[(2,1)] and c.store.read()==c.old
   assert c.ack() in (OK,FAULT,NEEDS)
   plan=P();assert l.atlas_file_hps_owner_prepare(c.service,7,C.byref(plan))==DENIED and not plan
   print('PASS ambiguous ADW1 GO no replay or new owner',flush=True)
  finally:c.close()
  for f in ('changed-reset','reassert-reset'):
   c=Native(d/f)
   try:
    c.bind();assert c.select()==0;c.capture(b'retain permanently');c.scope=3;assert c.run()==0
    _,job=c.result()
    if f=='changed-reset':c.resetgen+=1
    else:c.fresh=True
    assert c.ack()==FAULT and c.j.snapshot()['phase']==RESOLVED and bytes(c.result()[1])==bytes(job)
    c.resetgen=42;c.fresh=False
    assert c.ack()==FAULT and c.j.snapshot()['phase']==RESOLVED and bytes(c.result()[1])==bytes(job)
    assert l.atlas_file_hps_service_release_gate(c.service)==0
    print('PASS permanent fence on invalid reset lifetime',f,flush=True)
   finally:c.close()
if __name__=='__main__':main()

"""Actual protected C transport -> actual ATB2/ATO2 RTL, no physical access.
Full-image typed readback is verified separately; these bounded control,
partial upload and lost-ACK cases exercise the new common host adapter.
"""
import argparse,ctypes as C,tempfile
from pathlib import Path
from atlas_hps_kio_register_bus import KioRegisterBus
from atlas_hps_protected_rtl_fixture import Protected,compile_atb2
from test_atlas_document_admin_client import LifetimeDocBus,compile_document
from test_atlas_file_hps_service import load_service
from test_atlas_file_admin_client import IO as AdminIO,FENCE
from test_atlas_file_hps_link import IO,READ32,WRITE32,LIVE
from test_atlas_native_doc_witness_client import Io,READ,WRITE,CODE
from test_atlas_board_reset_journal import Provider
from atlas_overlay_register_client_v2 import RegisterTransportV2
from atlas_overlay_host import Request,HALT,BEGIN_LOAD,WRITE_WORD,ABORT_LOAD,EMPTY,WRITING,ZERO_DIGEST,OverlayLoadError
from test_atlas_file_rpc import ROOT
P=C.c_void_p

def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--boot-anchor',action='store_true');a=p.parse_args();iv=a.iverilog_root.resolve()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);extra=[ROOT/'Software/tools/atlas_hps_device_client.c',ROOT/'Software/driver/atlas_hps_transport_core.c',ROOT/'Software/driver/atlas_hps_continuity_policy.c',ROOT/'Software/tools/atlas_file_admin_client.c']
  if a.boot_anchor:extra.append(ROOT/'Software/driver/atlas_hps_lifetime_core.c')
  l=load_service(d/'client.so',extra)
  l.atlas_file_admin_open_document_lifetime.argtypes=[C.POINTER(AdminIO),C.c_uint,C.POINTER(P)];l.atlas_file_admin_open_document_lifetime.restype=C.c_int
  for name in ('claim_loader','stop_all'):
   func=getattr(l,'atlas_file_admin_'+name);func.argtypes=[P];func.restype=C.c_int
  l.atlas_file_admin_destroy.argtypes=[P];l.atlas_file_admin_destroy.restype=None
  afsm=compile_document(iv,d/'afsm',1,heartbeat=250000000);atb=compile_atb2(iv,d/'atb')
  @READ32
  def rd(*_):return -1
  @WRITE32
  def wr(*_):return -1
  @LIVE
  def live(*_):return 0
  @READ
  def docrd(*_):return -1
  @WRITE
  def docwr(*_):return -1
  @CODE
  def code(*_):return 0
  raw=IO(None,rd,wr,live);doc=Io(None,docrd,docwr,code)
  for case in ('abort','lost-ack'):
   b=LifetimeDocBus(afsm);b.op(4,d=31);b.op(8,d=7);errors=[];provider=Provider()
   @FENCE
   def revoke(_):b.fences+=1;b.op(6)
   k=Protected(l,atb,b,provider,raw,raw,doc,revoke,errors,loader=True,boot_anchor=a.boot_anchor);admin=P()
   try:
    assert l.atlas_file_admin_open_document_lifetime(C.byref(k.admin),32,C.byref(admin))==0
    assert l.atlas_file_admin_claim_loader(admin)==0
    # Mirror only the actual protected guard's observed loader lease
    # into the separate ATB2 fixture; no guest request grants access.
    assert b.op(1,2)&4;k.atb.op(3,d=1)
    bus=KioRegisterBus(l,k.client);t=RegisterTransportV2(bus)
    s=t.read_status();assert s.lease_active and s.cpu_blocked and s.host_hold and not s.image_ready
    if case=='lost-ack':
     k.lose_atb_ack=True
     before=k.writes
     try:t.exchange(Request(HALT,s.epoch,s.sequence))
     except OverlayLoadError as e:assert 'no retry' in str(e)
     else:raise AssertionError('lost acknowledgement succeeded')
     assert k.atb_acks==1 and k.atb_go==1 and b.fences==1
     count=k.writes
     try:bus.write_words(((35,0x41434b21),))
     except OverlayLoadError:pass
     else:raise AssertionError('lost ack could be replayed')
     assert k.writes==count and count>before
     assert not k.atb.op(1,1)&1 and k.atb.op(1,1)&32
    else:
     for op,kwargs in [(HALT,{}),(BEGIN_LOAD,dict(pages=8,digest='12'*32)),(WRITE_WORD,dict(address=0,word=0x1234)),(WRITE_WORD,dict(address=1,word=0xabcd)),(ABORT_LOAD,{})]:
      s=t.read_status();r=t.exchange(Request(op,s.epoch,s.sequence,**kwargs));assert r.code==0
      if op==BEGIN_LOAD:assert t.read_status().phase==WRITING
      if op==WRITE_WORD:assert t.read_status().written==kwargs['address']+1
     s=t.read_status();assert s.phase==EMPTY and not s.image_ready and s.cpu_blocked and s.written==2 and s.verified==0 and not s.load_active and s.digest==ZERO_DIGEST,s
     assert k.atb_acks==k.atb_go==5 and not b.fences
     assert l.atlas_file_admin_stop_all(admin)==0
    assert not errors,errors
    print('PASS protected typed ATB2',case,'transactions',k.atb_go,'ACK',k.atb_acks,'KIO calls',k.ops,flush=True)
   finally:
    l.atlas_file_admin_destroy(admin);k.close();b.close()
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Actual protected C core/admin client, minted C anchor, actual RTL buses.
Independent physical reset evidence is synthetic; no hardware access.
"""
import argparse,ctypes as C,tempfile
from pathlib import Path
from atlas_hps_protected_rtl_fixture import Protected,compile_atb2
from test_atlas_document_admin_client import LifetimeDocBus,compile_document
from test_atlas_file_hps_service import load_service
from test_atlas_file_admin_client import IO as AdminIO,FENCE
from test_atlas_file_hps_link import IO,READ32,WRITE32,LIVE
from test_atlas_native_doc_witness_client import Io,READ,WRITE,CODE
from test_atlas_board_reset_journal import Provider
from test_atlas_file_rpc import ROOT
P=C.c_void_p

def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args();iv=a.iverilog_root.resolve()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);extra=[ROOT/'Software/tools/atlas_hps_device_client.c',ROOT/'Software/driver/atlas_hps_transport_core.c',ROOT/'Software/driver/atlas_hps_continuity_policy.c',ROOT/'Software/driver/atlas_hps_lifetime_core.c',ROOT/'Software/tools/atlas_file_admin_client.c']
  l=load_service(d/'client.so',extra)
  for name in ('open_document_lifetime','open_document_continuity'):
   f=getattr(l,'atlas_file_admin_'+name);f.argtypes=[C.POINTER(AdminIO),C.c_uint,C.POINTER(P)];f.restype=C.c_int
  for name in ('claim_loader','start_manager','stop_manager','stop_all','request_continuity_shutdown'):
   f=getattr(l,'atlas_file_admin_'+name);f.argtypes=[P];f.restype=C.c_int
  l.atlas_file_admin_destroy.argtypes=[P];l.atlas_file_admin_destroy.restype=None
  afsm=compile_document(iv,d/'afsm',1,heartbeat=250000000,continuity=1);afsm3=compile_document(iv,d/'afsm3',1,heartbeat=250000000);atb=compile_atb2(iv,d/'atb')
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
  for case in ('normal','reset-loss','lost-arm','legacy-reject','v4-reject-v3'):
   b=LifetimeDocBus(afsm3 if case=='v4-reject-v3' else afsm);b.op(4,d=31);b.op(8,d=7);errors=[];provider=Provider()
   @FENCE
   def revoke(_):
    try:b.fences+=1;b.op(6 if case=='v4-reject-v3' else 9)
    except Exception as e:errors.append(e)
   k=Protected(l,atb,b,provider,raw,raw,doc,revoke,errors,loader=True,boot_anchor=True,continuity=case!='v4-reject-v3');admin=P()
   try:
    if case in ('legacy-reject','v4-reject-v3'):
     fn=l.atlas_file_admin_open_document_lifetime if case=='legacy-reject' else l.atlas_file_admin_open_document_continuity
     assert fn(C.byref(k.admin),32,C.byref(admin))==2 and not admin and not b.writes and not b.fences
     print('PASS explicit protected profile mismatch rejected',case)
     continue
    assert l.atlas_file_admin_open_document_continuity(C.byref(k.admin),32,C.byref(admin))==0
    assert l.atlas_file_admin_start_manager(admin)==2 and not b.writes
    assert l.atlas_file_admin_claim_loader(admin)==0
    assert b.op(1,2)&4;k.atb.op(3,d=1);b.op(3)
    if case=='lost-arm':
     old=b.write
     def lose_arm(_,w,v):
      rc=old(_,w,v)
      return -1 if w==22 else rc
     b.write=lose_arm
     assert l.atlas_file_admin_start_manager(admin)==3
     assert [w for w,v in b.writes if w==22]==[22] and not any(w==9 and v&255==3 for w,v in b.writes) and b.fences==1
    else:
     assert l.atlas_file_admin_start_manager(admin)==0 and b.op(1,21)==0x1bf
     assert l.atlas_file_admin_request_continuity_shutdown(admin)==2 and b.fences==0
     assert l.atlas_file_admin_stop_manager(admin)==0
     assert l.atlas_file_admin_start_manager(admin)==0 and [w for w,v in b.writes if w==22]==[22]
     if case=='reset-loss':
      b.op(9);assert l.atlas_file_admin_stop_manager(admin)==3 and b.fences==1
     else:
      assert l.atlas_file_admin_stop_manager(admin)==0
      n=len(b.writes);assert l.atlas_file_admin_stop_all(admin)==2 and len(b.writes)==n
      assert l.atlas_file_admin_request_continuity_shutdown(admin)==0 and b.fences==1 and len(b.writes)==n
    n=len(b.writes);assert l.atlas_file_admin_start_manager(admin)!=0 and len(b.writes)==n
    assert not errors,errors
    print('PASS protected client + actual C boot anchor + AFSM v4 RTL',case)
   finally:
    if admin:l.atlas_file_admin_destroy(admin)
    k.close();b.close();assert b.p.returncode==0 and not errors,errors
if __name__=='__main__':main()

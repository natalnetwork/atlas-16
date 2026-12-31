"""AFSM v3 read-only lifetime observations against actual typed RTL.
The fixture supplies nonce-status stimuli, not an actual reset generation.
"""
import argparse,ctypes as C,tempfile
from pathlib import Path
from test_atlas_document_admin_client import compile_document,DocBus
from test_atlas_file_admin_client import load,IO,compile_afsm
from test_atlas_file_hps_link import OK,DENIED,FAULT

class Observation(C.Structure):
 _fields_=[('board_status',C.c_uint32),('document_status',C.c_uint32),('lifetime_status',C.c_uint32)]
class LifeBus(DocBus):
 def __init__(self,cmd):
  self.life_mask=0;self.life_reads=0;self.life_inject=None;self.life_fail=False
  super().__init__(cmd)
 def read(self,ctx,reg,p):
  if reg==19 and self.life_fail:return -1
  rc=super().read(ctx,reg,p)
  if not rc and reg==19:
   self.life_reads+=1
   p[0]^=self.life_mask
   if self.life_inject:self.life_inject(self)
  return rc
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);iv=a.iverilog_root.resolve();l=load(d/'admin.so');v=C.c_void_p
  for f in (l.atlas_file_admin_open_document,l.atlas_file_admin_open_document_lifetime):
   f.argtypes=[C.POINTER(IO),C.c_uint,C.POINTER(v)];f.restype=C.c_int
  obs=l.atlas_file_admin_observe_lifetime;obs.argtypes=[v,C.POINTER(Observation)];obs.restype=C.c_int
  legacy=compile_afsm(iv,d/'v1');v2=compile_document(iv,d/'v2');v3=compile_document(iv,d/'v3',1)
  def opened(cmd=v3,f=None,flags=7,drains=31):
   b=LifeBus(cmd)
   if cmd==v3:b.op(4,d=drains);b.op(8,d=flags)
   h=v();fn=f or l.atlas_file_admin_open_document_lifetime
   rc=fn(C.byref(b.io),8,C.byref(h))
   return b,h,rc
  for cmd,fn in [(legacy,None),(v2,None),(v3,l.atlas_file_admin_open),(v3,l.atlas_file_admin_open_document)]:
   b,h,rc=opened(cmd,fn)
   try:assert rc==DENIED and not h and not b.writes and not b.fences
   finally:b.close()
  for flags,drains in [(0,31),(3,31),(7|8,31),(7|16,31),(7|32,31),(7,30),(7,29),(7,27),(7,23),(7,15),(4,31)]:
   b,h,rc=opened(flags=flags,drains=drains)
   try:assert rc==DENIED and not h and not b.writes and not b.fences,(flags,drains,rc)
   finally:b.close()
  print('PASS explicit v3 only; initial fresh, withdrawn and five drains required')
  for cmd,fn in [(legacy,l.atlas_file_admin_open),(v2,l.atlas_file_admin_open_document)]:
   b,h,rc=opened(cmd,fn)
   try:
    assert rc==OK and h
    o=Observation(1,2,3);assert obs(h,C.byref(o))==DENIED
    assert (o.board_status,o.document_status,o.lifetime_status)==(0,0,0) and b.life_reads==0 and not b.writes
    assert l.atlas_file_admin_stop_all(h)==OK
   finally:l.atlas_file_admin_destroy(h);b.close()
  print('PASS v1/v2 never read reserved lifetime register')

  def read(h):
   o=Observation(0xffffffff,0xffffffff,0xffffffff)
   rc=obs(h,C.byref(o))
   values=(o.board_status,o.document_status,o.lifetime_status)
   if rc!=OK:assert values==(0,0,0),values
   return rc,values
  def normal():
   b,h,rc=opened();assert rc==OK and h and b.life_reads>0
   return b,h
  b,h=normal()
  try:
   n=len(b.writes);rc,(_,doc,life)=read(h);assert rc==OK and doc==7 and life==15 and len(b.writes)==n
   assert l.atlas_file_admin_claim_loader(h)==OK;b.op(3)
   b.life_mask=8;n=len(b.writes);assert l.atlas_file_admin_start_manager(h)==DENIED and len(b.writes)==n
   b.life_mask=0;assert l.atlas_file_admin_start_manager(h)==OK
   # Two individually valid observations straddling a change are not atomic.
   fired=False
   def inject(peer):
    nonlocal fired
    if not fired:fired=True;peer.op(8,d=3)
   b.life_inject=inject;n=len(b.writes);assert read(h)[0]==DENIED and len(b.writes)==n and not b.fences
   b.life_inject=None;assert read(h)[0]==OK and read(h)[1][2]==11
   assert l.atlas_file_admin_stop_manager(h)==OK and l.atlas_file_admin_stop_all(h)==OK
   assert not b.fences
  finally:l.atlas_file_admin_destroy(h);b.close()
  print('PASS stable read-only diagnostics and withdrawal preflight')
  for case in ('reserved','inconsistent','fresh-reappears','lost-read','false-withdrawn','stop-withdrawal'):
   b,h=normal()
   try:
    if case=='reserved':b.life_mask=16
    elif case=='inconsistent':b.op(8,d=4)
    elif case=='fresh-reappears':
     b.op(8,d=3);assert read(h)[0]==OK
     b.op(8,d=7)
    elif case=='lost-read':b.life_fail=True
    elif case=='false-withdrawn':b.op(8,d=7|8);b.life_mask=8
    else:
     assert l.atlas_file_admin_claim_loader(h)==OK;b.op(3);assert l.atlas_file_admin_start_manager(h)==OK
     b.life_mask=8;n=len(b.writes)
     assert l.atlas_file_admin_stop_manager(h)==FAULT and len(b.writes)==n+1 and b.fences==1
    n=len(b.writes)
    if case!='stop-withdrawal':assert read(h)[0]==FAULT and b.fences==1
    assert l.atlas_file_admin_heartbeat(h)==FAULT and len(b.writes)==n and b.fences==1
   finally:
    if h:l.atlas_file_admin_destroy(h);b.close()
   print('PASS fail closed',case)
if __name__=='__main__':main()

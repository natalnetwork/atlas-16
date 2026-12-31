"""Explicit AFSM v2 C path tested against actual document RTL, no MMIO."""
import argparse,ctypes as C,subprocess,tempfile
from pathlib import Path
from test_atlas_file_admin_client import Bus,IO,load,compile_afsm
from test_atlas_file_hps_link import OK,DENIED,FAULT,Ingress,Rcp
from test_atlas_file_hps_service import ServiceNativePeer
from test_atlas_atx3_file_begin_transport import compile_core,app_prepare
from test_atlas_atx3_file_status import builds
from test_atlas_atx3_file_stream import streamapp
from test_atlas_dos_write_gate import Linked
import hashlib,struct
ROOT=Path(__file__).resolve().parents[1]
class DocBus(Bus):
 def __init__(self,cmd):
  self.mask=0;self.document_reads=0;self.inject=None
  super().__init__(cmd)
 def read(self,ctx,reg,p):
  rc=super().read(ctx,reg,p)
  if not rc and reg==18:
   self.document_reads+=1
   p[0]^=self.mask
   if self.inject:self.inject(self)
  return rc
class LifetimeDocBus(DocBus):
 def __init__(self,cmd):
  self.life_mask=0
  super().__init__(cmd)
 def read(self,ctx,reg,p):
  rc=super().read(ctx,reg,p)
  if not rc and reg==19:p[0]^=self.life_mask
  return rc
def compile_document(iv,path,lifetime=0,heartbeat=2000,continuity=0):
 hw=ROOT/'Hardware';libs=iv/'lib/x86_64-linux-gnu/ivl'
 subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-DAFSM_DOCUMENT_STREAM','-s','tb_atlas_document_supervisor_mmio',f'-Ptb_atlas_document_supervisor_mmio.LIFETIME={lifetime}',f'-Ptb_atlas_document_supervisor_mmio.TEST_HEARTBEAT_TICKS={heartbeat}',f'-Ptb_atlas_document_supervisor_mmio.CONTINUITY={continuity}','-o',str(path),
                 *map(str,[hw/'atlas_file_supervisor_mmio.sv',hw/'atlas_fpga_continuity_guard.sv',hw/'atlas_file_admin_window.sv',hw/'atlas_file_board_authority.sv',hw/'tb_atlas_document_supervisor_mmio.sv'])],check=True)
 return [str(iv/'bin/vvp'),'-M',str(libs),str(path)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--font',type=Path);p.add_argument('--lifetime',action='store_true');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);l=load(d/'admin.so');iv=a.iverilog_root.resolve()
  l.atlas_file_admin_open_document.argtypes=[C.POINTER(IO),C.c_uint,C.POINTER(C.c_void_p)];l.atlas_file_admin_open_document.restype=C.c_int
  if a.lifetime:
   l.atlas_file_admin_open_document_lifetime.argtypes=[C.POINTER(IO),C.c_uint,C.POINTER(C.c_void_p)];l.atlas_file_admin_open_document_lifetime.restype=C.c_int
  BusClass=LifetimeDocBus if a.lifetime else DocBus
  open_doc=l.atlas_file_admin_open_document_lifetime if a.lifetime else l.atlas_file_admin_open_document
  cmd=compile_document(iv,d/'doc',int(a.lifetime));legacy=compile_afsm(iv,d/'v1')
  def open_(b,v2,polls=8):
   h=C.c_void_p();f=open_doc if v2 else l.atlas_file_admin_open
   return f(C.byref(b.io),polls,C.byref(h)),h
  for cc,v2 in ((cmd,False),(legacy,True)):
   b=BusClass(cc)
   try:
    rc,h=open_(b,v2);assert rc==DENIED and not h and not b.writes
   finally:b.close()
  print('PASS explicit profile only; no downgrade')
  def started(b):
   if a.lifetime:b.op(4,d=31);b.op(8,d=7)
   rc,h=open_(b,True);assert rc==OK and h and b.document_reads>0
   assert l.atlas_file_admin_claim_loader(h)==OK
   b.op(3)
   return h
  b=BusClass(cmd);h=started(b)
  try:
   for missing in (1,2,4,8,16):
    b.op(4,d=31^missing);before=len(b.writes)
    assert l.atlas_file_admin_start_manager(h)==DENIED and len(b.writes)==before
   b.op(4,d=31);assert l.atlas_file_admin_start_manager(h)==OK
   n=len(b.writes);assert l.atlas_file_admin_publish_owner(h,None)==DENIED and len(b.writes)==n
   assert l.atlas_file_admin_stop_manager(h)==OK
   assert l.atlas_file_admin_stop_all(h)==OK and not b.fences
  finally:l.atlas_file_admin_destroy(h);b.close()
  print('PASS 5 independent drains checked before writes, valid manager and shutdown')
  for case in ('stop-h','stop-c','stop-composite','reserved-bit','lost-write','code-fault-observation'):
   b=BusClass(cmd);h=started(b)
   try:
    b.op(4,d=31);assert l.atlas_file_admin_start_manager(h)==OK
    if case.startswith('stop-'):
     bit={'stop-h':4,'stop-c':8,'stop-composite':16}[case]
     b.op(4,d=31^bit);n=len(b.writes)
     assert l.atlas_file_admin_stop_manager(h)==FAULT and len(b.writes)==n+1 and b.fences==1
    elif case=='reserved-bit':
     b.mask=16;n=len(b.writes);assert l.atlas_file_admin_heartbeat(h)==FAULT and len(b.writes)==n and b.fences==1
    elif case=='lost-write':
     b.lose_write=True;n=len(b.writes);assert l.atlas_file_admin_heartbeat(h)==FAULT and len(b.writes)==n+1 and b.fences==1
    else:
     # Typed bus fixture directly stages a test identity only to exercise
     # C readback; not the managed opaque publication path.
     seq=b.op(1,3)
     for reg,val in ((4,1),(5,0),(6,1),(7,0),(8,7)):b.op(2,reg,val)
     b.op(2,9,(seq<<8)|4)
     # C client detects externally consumed sequence; must never adopt.
     b.op(4,d=63);n=len(b.writes)
     g=Ingress(1,1,7);assert l.atlas_file_admin_observe_owner(h,C.byref(g))==FAULT and len(b.writes)==n and b.fences==1
    n=len(b.writes);assert l.atlas_file_admin_heartbeat(h)==FAULT and len(b.writes)==n and b.fences==1
   finally:l.atlas_file_admin_destroy(h);b.close()
   print('PASS fail closed',case)
  if not a.font:return
  raw,labels,_=builds(a.font);assert hashlib.sha256(raw).hexdigest()=="9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b"
  rom=d/"rom";rom.write_text("".join(f"{w:04x}\n" for w in struct.unpack("<90112H",raw)))
  # The same independently observed pinned CPU/service entry as
  # the previous managed owner tests, without a fake plan object.
  args=dict(entry="DOS1D_APP_BOUNDARY",return_="KEY_POLL",read="APP_READ",commit="APP_COMMIT",timer="TIMER_ISR",kernel="KERNEL_START",kernel_return="CONSOLE_STEP",call="SHELL_APP_RENDER_OK",done="DOS2K_DONE",trap="DOS2K_TRAP",page="DOS2K_PAGE",ret="DOS2K_RETURN_WRITE",crc="DOS2K_REQUEST_CRC",txpc="DOS2K_TRANSPORT",replycrc="DOS2K_CRC_INIT",semantic="DOS2K_RESPONSE_SEMANTIC",
    soft_req="DOS2L_REQUEST_SOFT",soft_reply="DOS2L_REPLY_SOFT",hw_start="DOS2L_CRC_DRIVER",hw_end="DOS2L_CRC_END",irqpc="DOS2L_CRC_PUSHED",pending="DOS2O_PENDING",resume="DOS2O_RESUME",pendwrite="DOS2O_PENDING_WRITE",
    app_first="SHELL_APP_BEGIN",app_loaded="SHELL_APP_LOADED",app_started="SHELL_APP_STARTED",app_render="SHELL_APP_RENDER",app_key="SHELL_APP_KEY",app_key_done="SHELL_APP_KEY_DONE",app_reply="DOS2X_REPLY_BODY",app_restore="SHELL_APP_RESTORE",app_toggle="SHELL_APP_TOGGLE",native_call="DOS2K_CALL",echo_start="DOS2W_ECHO_BEGIN",echo_end="DOS2W_ECHO_END",app_trap="DOS2W_TRAP",typed_trap="DOS2U_TRAP",loader_trap="DOS2R_LOADER_TRAP",owner_trap="DOS_OWNER_STOP",app_error="SHELL_APP_ERROR",x_restore="DOS2X_RESTORE_WRITE",y_echo_start="DOS2Y_ECHO_BEGIN",y_echo_end="DOS2Y_ECHO_END")
  native=compile_core(a.iverilog_root.resolve(),d/"rtl",True,False,True,grant=True,witness_labels=labels)+[f"+rom={rom}"]+[f"+{k.rstrip('_')}={labels[v][1]}" for k,v in args.items()]
  b=BusClass(cmd);h=started(b);b.op(4,d=31);assert l.atlas_file_admin_start_manager(h)==OK
  c=ServiceNativePeer(l,d/'managed',Linked(native),True,managed=True)
  plan=C.c_void_p()
  try:
   app_prepare(c,streamapp(b'NEW.BIN',b'xy',(b'x',b'y')))
   assert c.finish()==OK
   g=Ingress();r=Rcp()
   assert l.atlas_file_hps_owner_prepare(c.service,7,C.byref(plan))==OK and plan
   assert l.atlas_file_hps_owner_view(plan,C.byref(g),C.byref(r))==OK
   for missing in (4,8,16):
    b.op(4,d=31^missing);before=len(b.writes)
    assert l.atlas_file_admin_publish_owner(h,plan)==DENIED and len(b.writes)==before
   b.op(4,d=63);before=len(b.writes)
   assert l.atlas_file_admin_publish_owner(h,plan)==DENIED and len(b.writes)==before
   b.op(4,d=31)
   if a.lifetime:
    b.life_mask=8;before=len(b.writes)
    assert l.atlas_file_admin_publish_owner(h,plan)==DENIED and len(b.writes)==before
    b.life_mask=0
   assert l.atlas_file_admin_publish_owner(h,plan)==OK
   assert l.atlas_file_admin_observe_owner(h,C.byref(g))==OK
   if a.lifetime:
    assert b.op(1,19)==3 # actual independent owner admission consumed aggregate
    b.life_mask=8;assert l.atlas_file_admin_observe_owner(h,C.byref(g))==DENIED
    b.life_mask=0;assert l.atlas_file_admin_observe_owner(h,C.byref(g))==OK
   # Deliberately corrupt a host read without touching actual owner;
   # the independent extra bit must still deny a live observation.
   b.mask=8;assert l.atlas_file_admin_observe_owner(h,C.byref(g))==DENIED
   b.mask=0;assert l.atlas_file_admin_observe_owner(h,C.byref(g))==OK
   b.op(4,d=63);assert l.atlas_file_admin_observe_owner(h,C.byref(g))==DENIED
   assert l.atlas_file_admin_stop_owner(h)==OK
   if a.lifetime:assert b.op(1,19)==11
   assert l.atlas_file_hps_owner_cancel(C.byref(plan))==OK and not plan
   assert c.close_service()==OK
   assert l.atlas_file_admin_stop_manager(h)==OK
   assert l.atlas_file_admin_stop_all(h)==OK
   assert not b.fences
  finally:
   if plan:l.atlas_file_hps_owner_cancel(C.byref(plan))
   c.close();l.atlas_file_admin_destroy(h);b.close()
  print(f'PASS real durable opaque plan → document AFSM v{3 if a.lifetime else 2} actual guard, 3 drains, code loss, withdrawal')
if __name__=='__main__':main()

"""Actual C supervisor and distinct HPS grant registers driven over RTL.

The independent CPU owner/boot/lease and mount witness are still fixture
inputs. No direct fixture grant install, guest-chosen grant, or real media.
"""
import ctypes as C
from test_atlas_file_hps_bulk_native import NativePeer
from test_atlas_file_hps_link import IO,READ32,WRITE32,LIVE,Ingress,rcp,OK,FAULT,DENIED
from test_atlas_file_journal import CLEAR
from test_atlas_file_rpc import ROOT

def load_grant(l):
 v=C.c_void_p
 l.atlas_file_hps_grant_create.argtypes=[C.POINTER(IO),C.c_uint];l.atlas_file_hps_grant_create.restype=v
 l.atlas_file_hps_grant_destroy.argtypes=[v];l.atlas_file_hps_grant_destroy.restype=None
 l.atlas_file_hps_grant_bind.argtypes=[v,v,C.POINTER(Ingress),C.c_void_p,C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint16)]
 l.atlas_file_hps_grant_bind.restype=C.c_int
 l.atlas_file_hps_grant_pump.argtypes=[v,v,C.c_uint64];l.atlas_file_hps_grant_pump.restype=C.c_int
 l.atlas_file_hps_grant_finish.argtypes=[v,v];l.atlas_file_hps_grant_finish.restype=C.c_int
 return l

class GrantNativePeer(NativePeer):
 def __init__(self,l,root,link,live,**opts):
  super().__init__(load_grant(l),root,link,live,**opts)
  self.grant_reads=0;self.grant_writes=[];self.grant_fault=None;self.grant_alter=None
  self.g_rd=READ32(self.read_grant);self.g_wr=WRITE32(self.write_grant);self.g_lv=LIVE(self.live)
  self.gio=IO(None,self.g_rd,self.g_wr,self.g_lv)
  self.grant=l.atlas_file_hps_grant_create(C.byref(self.gio),10000);assert self.grant
 def read_grant(self,_,reg,out):
  try:
   self.grant_reads+=1;v=self.link_native.op(51,reg,0,15)['data']
   if self.grant_fault:
    result=self.grant_fault('R',reg,v)
    if isinstance(result,tuple):v=result[0]
    elif result is not None:return result
   out[0]=v;return 0
  except Exception as e:self.errors.append(e);return -1
 def write_grant(self,_,reg,val):
  try:
   value=self.grant_alter(reg,val) if self.grant_alter else val
   self.grant_writes.append((reg,value))
   self.link_native.op(50,reg,value,15)
   if self.grant_fault:
    result=self.grant_fault('W',reg,val)
    if result is not None:return result
   return 0
  except Exception as e:self.errors.append(e);return -1
 def bind(self,lease=1,expected=OK):
  self.identity=(self.boot,lease,7);self.witness=self.store.read().receipt
  self.bus.op(5,self.boot,lease,7|0x10000)
  e=C.c_uint32();why=C.c_uint16();g=Ingress(*self.identity)
  r=self.l.atlas_file_hps_grant_bind(self.grant,self.s,C.byref(g),C.byref(rcp(self.witness)),self.t,C.byref(e),C.byref(why))
  assert r==expected,(r,why.value,expected)
  self.epoch=e.value
  if r!=OK:
   assert self.epoch==0
  else:
   fields={reg:val for reg,val in self.grant_writes if 8<=reg<=14}
   assert fields=={8:fields[8],9:self.boot&0xffffffff,10:self.boot>>32,11:lease&0xffffffff,12:lease>>32,13:7,14:self.epoch}
  return r
 def pump(self):
  self.t+=1;return self.l.atlas_file_hps_grant_pump(self.grant,self.s,self.t)
 def finish(self):return self.l.atlas_file_hps_grant_finish(self.grant,self.s)
 def close(self):
  self.l.atlas_file_hps_grant_destroy(self.grant)
  super().close()

def main():
 import argparse,hashlib,struct,json,tempfile
 from pathlib import Path
 from test_atlas_atx3_file_status import builds
 from test_atlas_atx3_file_stream import streamapp
 from test_atlas_atx3_file_begin_transport import compile_core,app_prepare
 from test_atlas_file_hps_bulk_link import load_bulk
 from test_atlas_dos_write_gate import Linked
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--case');a=p.parse_args()
 raw,l,b=builds(a.font);out={}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=d/'rom';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  lib=load_bulk(d/'lib.so',[ROOT/'Software/tools/atlas_file_hps_grant.c'])
  args=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',kernel='KERNEL_START',kernel_return='CONSOLE_STEP',call='SHELL_APP_RENDER_OK',done='DOS2K_DONE',trap='DOS2K_TRAP',page='DOS2K_PAGE',ret='DOS2K_RETURN_WRITE',crc='DOS2K_REQUEST_CRC',txpc='DOS2K_TRANSPORT',replycrc='DOS2K_CRC_INIT',semantic='DOS2K_RESPONSE_SEMANTIC',
   soft_req='DOS2L_REQUEST_SOFT',soft_reply='DOS2L_REPLY_SOFT',hw_start='DOS2L_CRC_DRIVER',hw_end='DOS2L_CRC_END',irqpc='DOS2L_CRC_PUSHED',pending='DOS2O_PENDING',resume='DOS2O_RESUME',pendwrite='DOS2O_PENDING_WRITE',
   app_first='SHELL_APP_BEGIN',app_loaded='SHELL_APP_LOADED',app_started='SHELL_APP_STARTED',app_render='SHELL_APP_RENDER',app_key='SHELL_APP_KEY',app_key_done='SHELL_APP_KEY_DONE',app_reply='DOS2X_REPLY_BODY',app_restore='SHELL_APP_RESTORE',app_toggle='SHELL_APP_TOGGLE',native_call='DOS2K_CALL',echo_start='DOS2W_ECHO_BEGIN',echo_end='DOS2W_ECHO_END',app_trap='DOS2W_TRAP',typed_trap='DOS2U_TRAP',loader_trap='DOS2R_LOADER_TRAP',owner_trap='DOS_OWNER_STOP',app_error='SHELL_APP_ERROR',x_restore='DOS2X_RESTORE_WRITE',y_echo_start='DOS2Y_ECHO_BEGIN',y_echo_end='DOS2Y_ECHO_END')
  cmd=compile_core(a.iverilog_root.resolve(),d/'rtl',True,False,True,grant=True)+[f'+rom={rom}']+[f'+{k.rstrip("_")}={l[v][1]}' for k,v in args.items()]
  for case in ('wrong-cap','lost-go','mismatched-reply','lost-ack','access-loss-after-go','witness-lost','bad-epoch','wrong-epoch','wrong-owner','rebind'):
   if a.case and a.case!=case:continue
   link=Linked(cmd);c=GrantNativePeer(lib,d/case,link,True);hit=[]
   try:
    app_prepare(c,streamapp(b'NEW.BIN',b'xy',(b'x',b'y')));print('actual START + independent owner proof',case,flush=True)
    before=link.op(10,3617)
    if case=='rebind':
     c.bind(lease=1);first=c.epoch;assert link.op(52)['data']==1
     assert c.finish()==OK and not link.op(52)['data']
     c.bind(lease=1,expected=DENIED);assert not link.op(52)['data']
     c.bind(lease=2);assert c.epoch>first and link.op(52)['data']==1
     assert c.finish()==OK and not link.op(52)['data']
     end=link.op(10,3617);assert not end['armed'] and not end['req'] and end['writes']==before['writes']
     assert sum(reg==16 for reg,val in c.grant_writes)==2 and c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
     out[case]={'grant_go_count':2,'epoch_increases':True,'old_lease_denied':True,'no_guest_writes':True,'image_unchanged':True,'drained':True}
     print('PASS DOS2ac',case,out[case],flush=True);continue
    def fault(kind,reg,value):
     if hit:return None
     if case=='wrong-cap' and kind=='R' and reg==0:hit.append(True);return (value^1,)
     if case=='mismatched-reply' and kind=='R' and reg==20:hit.append(True);return (value^1,)
     if kind=='W':
      if case=='lost-go' and reg==16 or case=='lost-ack' and reg==17:hit.append(True);return -1
      if case=='access-loss-after-go' and reg==16:hit.append(True);link.op(33,0)
      if case=='witness-lost' and reg==16:hit.append(True);c.enabled=False
     return None
    def alter(reg,value):
     if not hit and ((case in ('bad-epoch','wrong-epoch') and reg==14) or (case=='wrong-owner' and reg==13)):
      hit.append(True);return 0 if case=='bad-epoch' else value+1
     return value
    c.grant_fault=fault;c.grant_alter=alter;c.bind(expected=FAULT);assert hit==[True]
    c.grant_fault=None;c.grant_alter=None;c.enabled=True
    if case=='access-loss-after-go':link.op(33,1)
    link.op(32,32);assert not link.op(52)['data']
    assert c.finish()==OK
    end=link.op(10,3617)
    assert not end['req'] and not end['armed'] and end['writes']==before['writes'] and end['cmds']==before['cmds']
    assert not link.read(3616) and not link.read(3659) and c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
    goes=sum(reg==16 for reg,val in c.grant_writes)
    assert goes==(0 if case=='wrong-cap' else 1)
    out[case]={'grant_go_count':goes,'grant_reads':c.grant_reads,'no_guest_writes':True,'image_unchanged':True,'drained':True}
    print('PASS DOS2ac',case,out[case],flush=True)
   finally:c.close()
 if a.report:a.report.write_text(json.dumps(dict(rom_sha=hashlib.sha256(raw).hexdigest(),cases=out),indent=2)+'\n')
if __name__=='__main__':main()

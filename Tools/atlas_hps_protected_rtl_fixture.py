"""Device-side test fixture for real protected C dispatcher and client.
ATB2 capabilities, AFSM and native CPU/AFSB/AFGE/ADW1 are separate actual
RTL processes. Reset/configuration/kernel provenance remains synthetic.
No Linux device, physical addresses, real reset or storage touched.
"""
import ctypes as C,subprocess
from pathlib import Path
from test_atlas_board_reset_journal import Receipt
from test_atlas_file_admin_client import Bus,IO as AdminIO,FENCE
from test_atlas_file_hps_link import IO,LIVE
from test_atlas_native_doc_witness_client import Io,CODE
from test_atlas_file_rpc import ROOT
P=C.c_void_p
class Pins(C.Structure):
 _fields_=[('kernel_boot',C.c_uint8*16),('bitstream',C.c_uint8*32),('qsys_map',C.c_uint8*32)]
class Snapshot(C.Structure):_fields_=[('receipt',Receipt),('flags',C.c_uint32)]
OBS=C.CFUNCTYPE(C.c_int,P,C.POINTER(Snapshot))
PR=C.CFUNCTYPE(C.c_int,P,C.c_uint32,C.c_uint32,C.POINTER(C.c_uint32))
PW=C.CFUNCTYPE(C.c_int,P,C.c_uint32,C.c_uint32,C.c_uint32)
INVOKE=C.CFUNCTYPE(C.c_int,P,C.c_ulong,P,C.c_size_t)
class Backend(C.Structure):
 _fields_=[('context',P),('observe',OBS),('read32',PR),('write32',PW),('revoke',FENCE)]
class Core(C.Structure):
 _fields_=[('pins',Pins),('backend',Backend),('receipt',Receipt),('token',P),('state',C.c_uint32),('seen_nonfresh',C.c_uint32),('continuity',P)]

class ContinuityPolicy(C.Structure):
 _fields_=[('backend',Backend),('receipt',Receipt),('status',C.c_uint32),('rank',C.c_uint32),('arm_issued',C.c_uint32),('nonfresh',C.c_uint32),('phase',C.c_uint32)]

class AnchorEvidence(C.Structure):
 _fields_=[('flags',C.c_uint32),('bitstream',C.c_uint8*32),('qsys_map',C.c_uint8*32)]
ANCHOR_OBS=C.CFUNCTYPE(C.c_int,P,C.POINTER(AnchorEvidence))
class AnchorProvider(C.Structure):
 _fields_=[('context',P),('observe',ANCHOR_OBS),('read32',PR),('write32',PW),('revoke',FENCE)]
class AnchorTicket(C.Structure):
 _fields_=[('owner',P),('event',C.c_uint64)]
class AnchorCore(C.Structure):
 _fields_=[('boot',C.c_uint8*16),('last_event',C.c_uint64),('provider',AnchorProvider),
           ('receipt',Receipt),('phase',C.c_uint32),('bound',C.c_uint32),('nonfresh',C.c_uint32),('initialized',C.c_uint32)]
# Exact evidence constants, independently mirrored from the documented ABI.
RESET=1|2|4|8|16|32
CONFIG=RESET|64
LIVE_FLAGS=1|2|4|64|128|256|512
VIRGIN=1024
class BootAnchor:
 """Actual C anchor in front of actual C transport/RTL. Explicit fake
 manager/reset and entropy; only live AFSM freshness comes from RTL."""
 def __init__(self,protected):
  self.p=protected;self.l=protected.l;self.a=AnchorCore();self.t=AnchorTicket()
  self.initial=bytes(protected.provider.current);r=Receipt.from_buffer_copy(self.initial)
  self.stage=RESET;self.samples=0;self.owner=C.c_int(987654)
  self.callbacks=AnchorProvider(C.cast(C.byref(self.owner),P),ANCHOR_OBS(self.evidence),
                                PR(protected.read),PW(protected.write),FENCE(protected.revoke))
  for name,types in [
    ('init',[C.POINTER(AnchorCore),P]),
    ('claim',[C.POINTER(AnchorCore),C.POINTER(AnchorProvider),P,P,P,C.POINTER(AnchorTicket)]),
    ('step',[C.POINTER(AnchorCore),C.POINTER(AnchorTicket),C.c_int]),
    ('bind',[C.POINTER(AnchorCore),C.POINTER(AnchorTicket),C.POINTER(Pins)]),
    ('observe',[C.POINTER(AnchorCore),C.POINTER(AnchorTicket),C.POINTER(Snapshot)]),
    ('read',[C.POINTER(AnchorCore),C.POINTER(AnchorTicket),C.c_uint32,C.c_uint32,C.POINTER(C.c_uint32)]),
    ('write',[C.POINTER(AnchorCore),C.POINTER(AnchorTicket),C.c_uint32,C.c_uint32,C.c_uint32]),
    ('detach',[C.POINTER(AnchorCore),C.POINTER(AnchorTicket)])]:
   f=getattr(self.l,'atlas_lifetime_'+name);f.argtypes=types;f.restype=C.c_int
  self.l.atlas_lifetime_fence.argtypes=[C.POINTER(AnchorCore),C.POINTER(AnchorTicket)]
  self.l.atlas_lifetime_fence.restype=None
  assert self.l.atlas_lifetime_init(C.byref(self.a),r.kernel_boot)==0
  assert self.l.atlas_lifetime_claim(C.byref(self.a),C.byref(self.callbacks),r.bitstream,r.qsys_map,r.exclusive_session,C.byref(self.t))==0
  assert self.t.event==1  # C minted, not supplied by fake provider
  for phase,flags in ((2,RESET),(3,CONFIG),(4,LIVE_FLAGS|VIRGIN)):
   self.stage=flags;assert self.l.atlas_lifetime_step(C.byref(self.a),C.byref(self.t),phase)==0
  self.pins=Pins();assert self.l.atlas_lifetime_bind(C.byref(self.a),C.byref(self.t),C.byref(self.pins))==0
  self.backend=Backend(None,OBS(self.observe),PR(self.read),PW(self.write),FENCE(self.fence))
 def evidence(self,_,out):
  try:
   self.samples+=1
   # Compare the separate synthetic physical continuity source, never
   # copy any of its event/session/boot fields into a receipt.
   provider=self.p.provider
   if not provider.available or bytes(provider.current)!=self.initial:return -1
   flags=self.stage
   if flags&LIVE_FLAGS==LIVE_FLAGS:
    self.p.observations+=1
    fresh=bool(self.p.bus.op(1,19)&4) and provider.fresh
    flags=LIVE_FLAGS|(VIRGIN if fresh else 0)
   out[0]=AnchorEvidence(flags,provider.current.bitstream,provider.current.qsys_map);return 0
  except Exception as e:self.p.errors.append(e);return -1
 def observe(self,_,s):return self.l.atlas_lifetime_observe(C.byref(self.a),C.byref(self.t),s)
 def read(self,_,p,w,v):return self.l.atlas_lifetime_read(C.byref(self.a),C.byref(self.t),p,w,v)
 def write(self,_,p,w,v):return self.l.atlas_lifetime_write(C.byref(self.a),C.byref(self.t),p,w,v)
 def fence(self,_):self.l.atlas_lifetime_fence(C.byref(self.a),C.byref(self.t))
 def close(self):
  # Do not fake post-reset drain for a failed physical event in this test.
  # The entire synthetic board/boot instance is disposed after close.
  self.fence(None)
  assert self.l.atlas_lifetime_detach(C.byref(self.a),C.byref(self.t))==0

def compile_atb2(iv,exe):
 hw=ROOT/'Hardware';ivl=iv/'lib/x86_64-linux-gnu/ivl';top='tb_atlas_overlay_register_bridge_v2'
 subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-DATLAS_KIO_CAP_STREAM','-s',top,'-y',str(hw),'-Y','.sv','-o',str(exe),str(hw/(top+'.sv'))],check=True)
 return [str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]

class Protected:
 def __init__(self,l,atb_cmd,bus,provider,raw,grant,document,revoke,errors,loader=False,boot_anchor=False,continuity=False):
  self.l=l;self.bus=bus;self.provider=provider;self.raw=IO.from_buffer_copy(raw);self.grant=IO.from_buffer_copy(grant);self.document=Io.from_buffer_copy(document);self.emergency=revoke;self.errors=errors
  self.atb=Bus(atb_cmd);self.core=Core();self.token=C.c_int(1234);self.client=P()
  self.observations=0;self.ops=0;self.reads=0;self.writes=0;self.atb_reads=[];self.loader=loader;self.atb_go=0;self.atb_acks=0;self.lose_atb_ack=False
  self.cb=Backend(None,OBS(self.observe),PR(self.read),PW(self.write),FENCE(self.revoke))
  self.invoke=INVOKE(self.dispatch)
  for name,types in [('atlas_kio_core_init',[C.POINTER(Core),C.POINTER(Pins),C.POINTER(Backend)]),('atlas_kio_core_open',[C.POINTER(Core),P]),('atlas_kio_core_dispatch',[C.POINTER(Core),P,C.c_ulong,P,C.c_size_t]),('atlas_kio_client_create',[INVOKE,P,C.POINTER(Pins),C.POINTER(P)]),('atlas_kio_client_admin_io',[P,C.POINTER(AdminIO)]),('atlas_kio_client_file_io',[P,C.c_uint,P,LIVE,C.POINTER(IO)]),('atlas_kio_client_document_io',[P,P,CODE,C.POINTER(Io)])]:
   f=getattr(l,name);f.argtypes=types;f.restype=C.c_int
  l.atlas_kio_core_close.argtypes=[C.POINTER(Core),P];l.atlas_kio_core_close.restype=None
  l.atlas_kio_client_destroy.argtypes=[P];l.atlas_kio_client_destroy.restype=None
  self.pins=Pins(provider.current.kernel_boot,provider.current.bitstream,provider.current.qsys_map)
  self.anchor=BootAnchor(self) if boot_anchor else None
  if self.anchor:self.pins=self.anchor.pins;self.cb=self.anchor.backend
  if continuity:
   self.policy=ContinuityPolicy()
   l.atlas_kio_core_init_profile.argtypes=[C.POINTER(Core),C.POINTER(Pins),C.POINTER(Backend),C.c_uint32,C.POINTER(ContinuityPolicy)];l.atlas_kio_core_init_profile.restype=C.c_int
   assert l.atlas_kio_core_init_profile(C.byref(self.core),C.byref(self.pins),C.byref(self.cb),4,C.byref(self.policy))==0
  else:assert l.atlas_kio_core_init(C.byref(self.core),C.byref(self.pins),C.byref(self.cb))==0
  assert l.atlas_kio_core_open(C.byref(self.core),C.byref(self.token))==0,(self.errors,self.bus.errors)
  assert self.atb_reads==[0,2,0,2]
  assert l.atlas_kio_client_create(self.invoke,None,C.byref(self.pins),C.byref(self.client))==0
  self.admin=AdminIO();self.file_a=IO();self.file_g=IO();self.doc=Io()
  assert l.atlas_kio_client_admin_io(self.client,C.byref(self.admin))==0
  assert l.atlas_kio_client_file_io(self.client,3,raw.context,raw.live,C.byref(self.file_a))==0
  assert l.atlas_kio_client_file_io(self.client,4,grant.context,grant.live,C.byref(self.file_g))==0
  assert l.atlas_kio_client_document_io(self.client,document.context,document.code_live,C.byref(self.doc))==0
 def observe(self,_,out):
  try:
   self.observations+=1
   if not self.provider.available:return -1
   # Actual AFSM composite freshness read, plus independent explicit
   # protected platform receipt fixture. The device core also reads
   # actual initial AFSM/ATB2 capabilities independently.
   fresh=bool(self.bus.op(1,19)&4) and self.provider.fresh
   out[0]=Snapshot(self.provider.current,127|(128 if fresh else 0));return 0
  except Exception as e:self.errors.append(e);return -1
 def read(self,_,p,w,out):
  try:
   self.reads+=1
   if p==1:
    if not self.loader and w not in (0,2):return -1
    self.atb_reads.append(w);out[0]=self.atb.op(1,w);return 0
   if p==2:return self.bus.read(None,w,out)
   if p in (3,4):
    z=self.raw if p==3 else self.grant;return z.read32(z.context,w,out)
   if p==5:return self.document.read32(self.document.context,w,out)
   return -1
  except Exception as e:self.errors.append(e);return -1
 def write(self,_,p,w,v):
  try:
   self.writes+=1
   if p==1:
    if not self.loader:return -1
    self.atb.op(2,w,v)
    if w==28:self.atb_go+=1
    if w==35:
     self.atb_acks+=1
     if self.lose_atb_ack:return -1
    return 0
   if p==2:return self.bus.write(None,w,v)
   if p in (3,4):
    z=self.raw if p==3 else self.grant;return z.write32(z.context,w,v)
   if p==5:return self.document.write32(self.document.context,w,v)
   return -1
  except Exception as e:self.errors.append(e);return -1
 def revoke(self,_):
  if self.loader:self.atb.op(3,d=0)
  self.emergency(None)
 def dispatch(self,_,cmd,buf,sz):
  self.ops+=1
  return 0 if self.l.atlas_kio_core_dispatch(C.byref(self.core),C.byref(self.token),cmd,buf,sz)==0 else -1
 def close(self):
  self.l.atlas_kio_client_destroy(self.client)
  self.l.atlas_kio_core_close(C.byref(self.core),C.byref(self.token))
  if self.anchor:self.anchor.close()
  self.atb.close()

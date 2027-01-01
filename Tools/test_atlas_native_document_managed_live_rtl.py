"""Exact native Writer CPU/retirement + AFSB WNS1 + AFGE + ADW1 + C service.
Independent boot/mount and reset-generation authority remain explicit fixtures;
HPS association is actual coherent acknowledged WNS1/AFGE host context.
Disposable regular images only; not a physical driver or native SAVE UI.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile,os
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_native_writer_gate import harness
from test_atlas_native_document_lease import edit
from atlas_native_writer_identity import expected_image,PIN
from test_atlas_native_doc_wire import frame,reply
from test_atlas_file_rpc import ROOT,Rcp,Ingress,CODE,OUT,pyr,md,build_image,GenerationStore
from test_atlas_native_doc_witness_client import Io,READ,WRITE,CODE as CODE_PROOF,ROM
from test_atlas_native_doc_witness_lifetime import Life,Lifetime,PROOF
from test_atlas_file_hps_service import Config,load_service,JournalReadback
from test_atlas_file_hps_doc_service import bind_api,P
from test_atlas_file_hps_link import IO,READ32,WRITE32,LIVE,OK,DENIED,FAULT,NEEDS
from test_atlas_file_journal import NEW,CLEAR,RESOLVED,decode as decode_journal
from test_atlas_native_doc_jobs import Job
from test_atlas_native_document_wire_live_rtl import LiveRTL
from test_atlas_board_reset_journal import Provider,OBS,arr,decode as decode_board
from test_atlas_document_admin_client import LifetimeDocBus,compile_document
from test_atlas_file_admin_client import IO as AdminIO,FENCE

class PlatformIO(C.Structure):
 _fields_=[('context',C.c_void_p),('observe',OBS),('revoke',FENCE)]
class BridgeBus(LifetimeDocBus):
 """Device-side fixture connects two independent actual RTL simulations.
 Actual top wiring is separately tested; this is not physical HPS."""
 def __init__(self,cmd,actual):
  self.actual=actual;self.journal_path=None;self.stop_phases=[];self.lose_stop=False
  super().__init__(cmd)
 def sync(self):
  v=self.actual.op(24)['adw']
  drains=((v>>3)&1)|(((v>>4)&1)<<1)|((v&1)<<2)|((v&2)<<2)|(16 if v&31==31 else 0)
  life=((v>>5)&3)|(((v>>7)&1)<<2)|(0 if v&4 else 32)
  self.op(4,d=drains);self.op(8,d=life)
 def read(self,ctx,reg,p):
  if reg in (2,18,19):self.sync()
  return super().read(ctx,reg,p)
 def write(self,ctx,reg,v):
  if reg==9 and v&255==5 and self.journal_path:
   self.stop_phases.append(decode_journal(self.journal_path.read_bytes())['phase'])
  stop=reg==9 and v&255==5
  if self.lose_stop and stop:self.lose_write=True
  try:rc=super().write(ctx,reg,v)
  finally:self.lose_write=False
  if not rc and stop:
   # Actual v3 guard withdrawal is the only external native revoke
   # mirrored into the separate CPU simulation.
   if not self.op(1,2)&128:self.actual.op(25)
  return rc
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--epoch',action='store_true');p.add_argument('--bridge',action='store_true');p.add_argument('--protected-kio',action='store_true');p.add_argument('--boot-anchor',action='store_true');p.add_argument('--continuity',action='store_true');p.add_argument('--read-pipeline',action='store_true');p.add_argument('--case',choices=('normal','drain-loss','witness-loss','bad-crc','rom-deny','code-deny','owner-deny','epoch-loss','withdraw-loss'));a=p.parse_args()
 if a.continuity:
  if a.case not in (None,'normal'):p.error('continuity fixture currently covers the complete normal path only')
  a.case='normal';a.boot_anchor=True
 if a.boot_anchor:a.protected_kio=True
 if a.protected_kio:a.bridge=True
 if a.bridge:a.epoch=True
 opts=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True,writer_identity_candidate=True,writer_capture_candidate=True,writer_wire_candidate=True)
 raw,_,labels,_,_=build_rom(profile_source(a.font,True),**opts)
 assert hashlib.sha256(raw).hexdigest()==ROM;rom=struct.unpack('<90112H',raw)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);extra=[ROOT/'Software/tools/atlas_file_admin_client.c',Path(os.environ.get('ATLAS_ADMIN_BRIDGE_SOURCE',ROOT/'Software/tools/atlas_file_admin_lifetime_bridge.c'))] if a.bridge else []
  if a.protected_kio:extra.extend((ROOT/'Software/tools/atlas_hps_device_client.c',ROOT/'Software/driver/atlas_hps_transport_core.c',ROOT/'Software/driver/atlas_hps_continuity_policy.c'))
  if a.boot_anchor:extra.append(ROOT/'Software/driver/atlas_hps_lifetime_core.c')
  lib=bind_api(load_service(d/'live.so',extra))
  api=lib.atlas_file_hps_service_open_managed_doc_adw1_epoch if a.epoch else lib.atlas_file_hps_service_open_managed_doc_adw1;api.argtypes=[C.POINTER(Config),C.POINTER(Io),C.POINTER(Lifetime),C.POINTER(P)];api.restype=C.c_int
  if a.epoch:
   bind_epoch=lib.atlas_file_hps_service_bind_board_reset
   bind_epoch.argtypes=[P,C.c_void_p,C.c_void_p,OBS,C.c_void_p,C.POINTER(C.c_uint64)];bind_epoch.restype=C.c_int
   epoch_state=lib.atlas_file_hps_service_board_reset_state
   epoch_state.argtypes=[P,C.POINTER(C.c_uint64)];epoch_state.restype=C.c_int
  if a.bridge:
   admin_open=lib.atlas_file_admin_open_document_continuity if a.continuity else lib.atlas_file_admin_open_document_lifetime
   admin_open.argtypes=[C.POINTER(AdminIO),C.c_uint,C.POINTER(P)];admin_open.restype=C.c_int
   for name in ('claim_loader','heartbeat','start_manager','stop_manager','stop_all','request_continuity_shutdown'):
    fn=getattr(lib,'atlas_file_admin_'+name);fn.argtypes=[P];fn.restype=C.c_int
   lib.atlas_file_admin_publish_owner.argtypes=[P,P];lib.atlas_file_admin_publish_owner.restype=C.c_int
   lib.atlas_file_admin_observe_owner.argtypes=[P,C.POINTER(Ingress)];lib.atlas_file_admin_observe_owner.restype=C.c_int
   lib.atlas_file_admin_destroy.argtypes=[P];lib.atlas_file_admin_destroy.restype=None
   lib.atlas_file_admin_lifetime_bridge_create.argtypes=[P,C.POINTER(PlatformIO),C.POINTER(P)];lib.atlas_file_admin_lifetime_bridge_create.restype=C.c_int
   lib.atlas_file_admin_lifetime_bridge_io.argtypes=[P,C.POINTER(Lifetime)];lib.atlas_file_admin_lifetime_bridge_io.restype=C.c_int
   lib.atlas_file_admin_lifetime_bridge_bind.argtypes=[P,P,C.c_void_p,C.c_void_p,C.POINTER(C.c_uint64)];lib.atlas_file_admin_lifetime_bridge_bind.restype=C.c_int
   lib.atlas_file_admin_lifetime_bridge_destroy.argtypes=[P];lib.atlas_file_admin_lifetime_bridge_destroy.restype=None
   afsm_cmd=compile_document(a.iverilog_root.resolve(),d/'afsm',1,heartbeat=250000000 if a.protected_kio else 2000,continuity=int(a.continuity))
   if a.protected_kio:
    from atlas_hps_protected_rtl_fixture import Protected,compile_atb2
    atb_cmd=compile_atb2(a.iverilog_root.resolve(),d/'atb2')
    lib.atlas_kio_client_platform_io.argtypes=[P,C.POINTER(PlatformIO)];lib.atlas_kio_client_platform_io.restype=C.c_int
  iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';top='tb_native_document_wire_managed_cosim';exe=d/'rtl'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',top,f'-P{top}.READ_PIPELINE={int(a.read_pipeline)}','-o',str(exe),*[str(hw/x) for x in ('hack_cpu.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_file_guest_mmio.sv','atlas_file_transport.sv','atlas_file_bulk_mover.sv','atlas_file_hps_bulk_bridge.sv','atlas_file_hps_bulk_mmio.sv','atlas_file_authenticated_mmio.sv','atlas_file_grant_echo.sv','atlas_file_grant_hps.sv','atlas_native_doc_wire_scope.sv','atlas_ne2000_cdc_mailbox.sv','atlas_native_doc_witness_cdc.sv','atlas_native_doc_witness_window.sv','atlas_native_doc_code_guard.sv','atlas_native_doc_hps_service.sv','atlas_file_mmio_read_stability.sv',top+'.sv')]],check=True)
  (d/'rom').write_text(''.join(f'{w:04x}\n' for w in rom))
  cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe),f'+rom={d/"rom"}',*(f'+{arg}={labels[label][1]}' for arg,label in [('entry','WRITER_GATE_ENTRY'),('done','WRITER_GATE_DONE'),('stop','WRITER_GATE_STOP'),('drain','DOCW_POST_SCRUB'),('timer','TIMER_ISR')])]
  def row(data):return ' '.join(f'{w:04x}' for w in data)+'\n'
  tot=[0,0,0,0];denies=0;protected_failures=0
  for name,text in [('normal',b'Atlas16 actual three-port SAVE'),('drain-loss',b'Durable despite lost drain'),('witness-loss',b'Witness fault'),('bad-crc',b'CRC fault'),('rom-deny',b''),('code-deny',b''),('owner-deny',b''),('epoch-loss',b'Epoch invalidation'),('withdraw-loss',b'Lost independent STOP acknowledgement')]:
   if a.case and a.case!=name:continue
   if name=='epoch-loss' and not a.epoch:continue
   if a.bridge and name not in ('normal','epoch-loss','withdraw-loss'):continue
   if name=='withdraw-loss' and not a.bridge:continue
   m=harness(expected_image(),rom,labels)
   for k in text:edit(m,k)
   bank=m.ram[2806];mode=m.ram[2805];flags=mode+4*bank;state=m.banks[208+bank]
   assert state[0]==len(text) and bytes(state[64:64+len(text)])==text
   fixture=d/(name+'.fixture');fixture.write_text(f'{m.sel} {bank} {mode} {len(text)}\n'+row(m.ram)+row(m.banks[208])+row(m.banks[209]))
   actual=LiveRTL(cmd+[f'+fixture={fixture}'],name)
   root=d/name;root.mkdir();(root/'journal').mkdir(mode=0o700);store=GenerationStore.initialize(root/'store',build_image({'OLD.TXT':b'a'}));old=store.read()
   class Holder:pass
   h=Holder();h.service=P();h.admin=P();h.bridge=P();h.identity=None;h.prior=None;h.fault=False;h.pumps=0;h.errors=[];h.reads=[];h.writes=[];h.queries=[];h.ack=[];h.proofs=0;h.live_reads=0
   @READ32
   def ar(_,reg,out):
    try:
     out[0]=actual.op(20,reg)['adw']
     if reg>=32:h.reads.append(out[0])
     return 0
    except Exception as e:h.errors.append(e);return -1
   @WRITE32
   def aw(_,reg,value):
    try:
     if reg>=32:
      h.writes.append(value)
      if name=='bad-crc' and h.pumps==2 and reg==62:value^=0x1000000
     actual.op(21,reg,value);return 0
    except Exception as e:h.errors.append(e);return -1
   @READ32
   def gr(_,reg,out):
    try:out[0]=actual.op(22,reg)['adw'];return 0
    except Exception as e:h.errors.append(e);return -1
   @WRITE32
   def gw(_,reg,value):
    try:actual.op(23,reg,value);return 0
    except Exception as e:h.errors.append(e);return -1
   @LIVE
   def live(_,g,r):
    local=h.identity==(g.contents.boot,g.contents.lease,g.contents.owner) and h.prior==pyr(r.contents)
    if not local or not a.bridge:return int(local)
    h.live_reads+=1
    if h.live_reads%4==0 and lib.atlas_file_admin_heartbeat(h.admin)!=OK:return 0
    return int(lib.atlas_file_admin_observe_owner(h.admin,g)==OK)
   @READ
   def wrd(_,off,out):
    try:
     if name=='witness-loss' and off==8 and len(h.queries)==3:return -1
     out[0]=actual.op(16,off)['adw'];return 0
    except Exception as e:h.errors.append(e);return -1
   @WRITE
   def wwr(_,off,v):
    try:
     if off==2:h.queries.append(v)
     if off==15:h.ack.append(v)
     actual.op(17,off,v);return 0
    except Exception as e:h.errors.append(e);return -1
   @CODE_PROOF
   def code(_,rp,wp):
    return int(bytes(rp[:32])==hashlib.sha256(raw).digest() and bytes(wp[:32])==hashlib.sha256(struct.pack('<1480H',*m.ram[14752:16232])).digest() and h.identity is not None)
   provider=Provider()
   @OBS
   def platform(_,fresh,out):
    # Protected platform reset provenance is a fixture; actual raw
    # reset freshness/drain comes from the independently simulated RTL.
    if fresh:
     v=actual.op(24)['adw']
     if v&0x9f!=0x9f:return -1
    return provider.read(_,fresh,out)
   @PROOF
   def proof(_,out):
    try:
     h.proofs+=1;v=actual.op(24)['adw'];o=out.contents
     if a.epoch:
      generation=C.c_uint64()
      if epoch_state(h.service,C.byref(generation))!=0:return -1
      o.reset_generation=generation.value
     else:o.reset_generation=1
     o.host_drained=v&1;o.cpu_drained=(v>>1)&1;o.withdrawn=(v>>2)&1;o.fresh_reset=(v>>7)&1
     if h.fault:o.cpu_drained=0
     return 0
    except Exception as e:h.errors.append(e);return -1
   cfg=Config(os.fsencode(root/'journal'),os.fsencode(root/'store'),NEW,3,2000,10000,IO(None,ar,aw,live),IO(None,gr,gw,live))
   io=Io(None,wrd,wwr,code);lifetime=Lifetime(None,proof)
   if a.bridge:
    bus=BridgeBus(afsm_cmd,actual);bus.sync()
    @FENCE
    def revoke(_):
     try:bus.fences+=1;bus.op(9 if a.continuity else 6);actual.op(25)
     except Exception as e:h.errors.append(e)
    if a.protected_kio:
     protected=Protected(lib,atb_cmd,bus,provider,cfg.afsb,cfg.afge,io,revoke,h.errors,boot_anchor=a.boot_anchor,continuity=a.continuity)
     cfg.afsb=protected.file_a;cfg.afge=protected.file_g;io=protected.doc
     admin_io=protected.admin;pio=PlatformIO()
     assert lib.atlas_kio_client_platform_io(protected.client,C.byref(pio))==0
    else:admin_io=bus.io;pio=PlatformIO(None,provider.cb,revoke)
    assert admin_open(C.byref(admin_io),32,C.byref(h.admin))==OK
    assert lib.atlas_file_admin_claim_loader(h.admin)==OK
    bus.op(3)
    assert lib.atlas_file_admin_start_manager(h.admin)==OK
    assert lib.atlas_file_admin_lifetime_bridge_create(h.admin,C.byref(pio),C.byref(h.bridge))==OK
    assert lib.atlas_file_admin_lifetime_bridge_io(h.bridge,C.byref(lifetime))==OK

   assert api(C.byref(cfg),C.byref(io),C.byref(lifetime),C.byref(h.service))==OK
   j=JournalReadback(lib,h,root/'journal')
   try:
    if a.epoch:
     generation=C.c_uint64(999)
     assert epoch_state(h.service,C.byref(generation))!=0 and generation.value==0
     assert lib.atlas_file_hps_service_finish(h.service)==DENIED,"epoch service cannot start before durable proof"
     if a.bridge:
      assert lib.atlas_file_admin_lifetime_bridge_bind(h.bridge,h.service,arr(32,3),arr(32,4),C.byref(generation))==0,(actual.last,provider.calls)
     else:assert bind_epoch(h.service,arr(32,3),arr(32,4),platform,None,C.byref(generation))==0,(actual.last,provider.calls)
     assert generation.value==1 and decode_board((root/'journal'/'BOARD.ABR').read_bytes())[:3]==(1,1,1)
    assert lib.atlas_file_hps_service_finish(h.service)==OK,(actual.last,h.errors);print("STARTUP",name, flush=True)
    assert actual.op(24)["adw"]&0xe0==0xe0,"fresh proof must originate in both actual RTL nonce domains"
    plan=P();g=Ingress();r=Rcp();e=C.c_uint32();why=C.c_uint16()
    assert lib.atlas_file_hps_owner_prepare(h.service,m.ram[3610],C.byref(plan))==OK
    assert lib.atlas_file_hps_owner_view(plan,C.byref(g),C.byref(r))==OK
    h.identity=(g.boot,g.lease,g.owner);h.prior=pyr(r)
    if a.bridge:
     assert lib.atlas_file_admin_heartbeat(h.admin)==OK
     assert lib.atlas_file_admin_publish_owner(h.admin,plan)==OK
     seen=(bus.op(1,12)|(bus.op(1,13)<<32),bus.op(1,14)|(bus.op(1,15)<<32),bus.op(1,16))
     assert seen==h.identity;actual.op(0,*seen)
     assert lib.atlas_file_admin_heartbeat(h.admin)==OK
    else:actual.op(0,*h.identity)
    if name.endswith('-deny'):
     # Trusted external software proposal alone cannot authorize an
     # untrusted ROM, unprotected executable or absent native owner.
     actual.op(26,{'rom-deny':6,'code-deny':5,'owner-deny':3}[name])
     rc=lib.atlas_file_hps_owner_activate(C.byref(plan),0,C.byref(e),C.byref(why))
     assert rc!=OK and not e.value and not plan and not actual.op(10)['armed']
     assert store.read()==old and j.snapshot()['phase']==CLEAR and not h.queries
     assert lib.atlas_file_hps_service_finish(h.service)==OK
     denies+=1;print('PASS hardware trust admission rejected',name,flush=True)
     continue
    assert lib.atlas_file_hps_owner_activate(C.byref(plan),0,C.byref(e),C.byref(why))==OK,(why.value,e.value,actual.last,h.errors)
    print("BOUND",name,flush=True)
    assert actual.op(24)["adw"]&0x80==0,"actual independent owner admission consumes reset freshness before first GO"
    if name=='epoch-loss':
     provider.current.event=2
     code=lib.atlas_file_hps_doc_select(h.service,17,1,b'LIVE.TXT',0)
     assert code!=0 and not h.queries and store.read()==old
     if a.bridge:assert bus.fences==1 and not bus.op(1,2)&128
     provider.current.event=1
     generation=C.c_uint64(999)
     assert epoch_state(h.service,C.byref(generation))!=0 and generation.value==0
     assert lib.atlas_file_hps_doc_select(h.service,17,1,b'LIVE.TXT',0)!=0
     assert not h.queries and store.read()==old
     protected_failures+=1
     print("PASS sticky platform-epoch loss blocks native document job",flush=True)
     continue
    assert lib.atlas_file_hps_doc_select(h.service,17,1,b'LIVE.TXT',0)==0
    good=name in ('normal','drain-loss','withdraw-loss');checks=0
    for i in range(3 if good else 2):
     v=actual.op(14);print("NATIVE REQUEST",name,i,v["clocks"],flush=True);assert v['event']==1 and v['scope']==(2 if i==2 else 1),(name,i,v)
     h.reads.clear();h.writes.clear();h.pumps+=1
     pump=lib.atlas_file_hps_service_pump(h.service,h.pumps);print("PUMP",name,i,pump,flush=True)
     assert pump==(FAULT if name=='witness-loss' and i==1 else OK),(name,i,pump,actual.last,h.errors,h.queries,h.ack)
     payload=text.ljust(1024,b'\0')[i*512:(i+1)*512] if i<2 else bytes(512)
     assert struct.pack('<141I',*h.reads)==frame(g,e.value,1,flags,len(text),512*i,payload,1 if i<2 else 2)
     checks+=282
     if pump==OK:
      reply(struct.pack('<31I',*h.writes),g,e.value,1,flags,len(text),512 if i==0 else 1024,i+1,bytes(32) if i==0 else md(text),1 if i<2 else 2,r)
      checks+=62
    v=actual.op(14)
    if good:
     assert v['event']==2 and v['scope']==4 and v['state']==0,(name,v)
     assert lib.atlas_file_hps_doc_run(h.service,17,4)==CODE['INCOMPLETE'] and store.read()==old
     v=actual.op(14);assert v['event']==3 and v['scope']==3 and v['checks']==910,(name,v)
     assert lib.atlas_file_hps_doc_run(h.service,17,10)==0,(name,actual.last,h.errors)
     job=Job();assert lib.atlas_file_hps_doc_result(h.service,17,C.byref(job))==0 and job.id==17 and job.version==1 and job.result.outcome==OUT['COMMITTED']
     assert store.read().image==build_image({'OLD.TXT':b'a','LIVE.TXT':text}) and pyr(job.result.receipt)==store.read().receipt
     assert j.snapshot()['phase']==RESOLVED and j.snapshot()['digest']==md(text)
     if name=='withdraw-loss':
      bus.journal_path=root/'journal'/'EPOCH.AEJ'
      before=sum(reg==9 and val&255==5 for reg,val in bus.writes)
      bus.lose_stop=True
      assert lib.atlas_file_hps_doc_ack(h.service,17)==FAULT,(actual.last,bus.writes[-6:])
      assert decode_journal(bus.journal_path.read_bytes())['phase']==RESOLVED and store.read().receipt.generation==1
      assert sum(reg==9 and val&255==5 for reg,val in bus.writes)==before+1
      assert bus.fences>=1 and bus.stop_phases==[RESOLVED]
      assert lib.atlas_file_hps_doc_ack(h.service,17)!=OK
      assert sum(reg==9 and val&255==5 for reg,val in bus.writes)==before+1
      assert decode_journal(bus.journal_path.read_bytes())['phase']==RESOLVED and store.read().receipt.generation==1
      protected_failures+=1
      print('PASS uncertain external STOP retains resolved journal, never retries',flush=True)
      continue
     if name=='drain-loss':
      h.fault=True;assert lib.atlas_file_hps_doc_ack(h.service,17)==FAULT and j.snapshot()['phase']==RESOLVED
      saved=Job();assert lib.atlas_file_hps_doc_result(h.service,17,C.byref(saved))==0 and bytes(saved)==bytes(job)
      h.fault=False;assert lib.atlas_file_hps_doc_ack(h.service,17)==NEEDS
      k=C.c_uint8();rr=Rcp();assert lib.atlas_file_hps_service_recover(h.service,C.byref(k),C.byref(rr))==OK and pyr(rr)==store.read().receipt
     if a.bridge:bus.journal_path=root/'journal'/'EPOCH.AEJ'
     assert lib.atlas_file_hps_doc_ack(h.service,17)==OK and j.snapshot()['phase']==CLEAR
     assert store.read().receipt.generation==1
     if a.bridge:
      assert not bus.op(1,2)&128,"independent v3 owner actually withdrawn before durable journal release"
      assert not bus.fences and bus.stop_phases==[RESOLVED]
     checks+=len(text)+12
    else:
     assert v['event']==4 and v['scope']==0 and v['state']==6 and v['checks']==910,(name,v)
     assert store.read()==old
     # A failed witness may leave a real outstanding ADW1 reply; no
     # claim of safe close unless independent drain actually succeeds.
     rc=lib.atlas_file_hps_service_finish(h.service);assert rc in (OK,FAULT)
     assert store.read()==old
    assert not h.errors,h.errors
    assert h.queries==list(range(1,len(h.queries)+1)),h.queries
    if good:
     assert h.queries==h.ack
     assert actual.op(24)["adw"]&0xe0==0,"neither actual nonce domain may report fresh after successful queries and retirement"
    tot[0]+=v['clocks'];tot[1]+=v['checks']+checks;tot[2]+=len(h.queries);tot[3]+=1
    print('PASS actual CPU+three relative RTL ports+managed C',name,v['clocks'],'clocks',v['checks']+checks,'checks',len(h.queries),'queries',flush=True)
   finally:
    if h.service:lib.atlas_file_hps_service_abandon(h.service)
    if a.bridge:
     if h.bridge:lib.atlas_file_admin_lifetime_bridge_destroy(h.bridge)
     if h.admin:
      if name=='normal':
       assert lib.atlas_file_admin_stop_manager(h.admin)==OK
       if a.continuity:
        assert lib.atlas_file_admin_stop_all(h.admin)==DENIED
        assert [w for w,v in bus.writes if w==22]==[22]
        assert lib.atlas_file_admin_request_continuity_shutdown(h.admin)==OK and bus.fences==1
       else:assert lib.atlas_file_admin_stop_all(h.admin)==OK
      lib.atlas_file_admin_destroy(h.admin)
     if a.protected_kio:
      print('PROTECTED KIO',name,'calls',protected.ops,'reads',protected.reads,'writes',protected.writes,'samples',protected.observations,'anchor samples',protected.anchor.samples if protected.anchor else 0,flush=True)
      protected.close();assert not h.errors,h.errors
     bus.close()
    actual.close()
  print('PASS managed native actual RTL cases',tot[3],'clocks',tot[0],'checks',tot[1],'queries',tot[2],'trust admission denials',denies,'protected failure cases',protected_failures,flush=True)
if __name__=='__main__':main()

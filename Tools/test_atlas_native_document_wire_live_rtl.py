"""Exact linked native wire on synchronous CPU/guest frontend RTL,
real AFSB transport, actual retired witness and ADW1 CDC/window to the
compiled C supervisor/provider. Trusted boot/image/mount association
and initial committed Writer launch state are explicit fixtures.
No physical map, board access or guest SAVE ABI.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_native_writer_gate import harness
from test_atlas_native_document_lease import edit
from atlas_native_writer_identity import expected_image,PIN
from test_atlas_native_doc_wire import frame,reply,Provider
from test_atlas_document_capture import Seal,bind
from test_atlas_file_rpc import ROOT,Rcp,Ingress,CODE,OUT,Result,rcp,pyr,md,build_image
from test_atlas_file_supervisor import Scenario,Backend,Transport,OK,FAULT
from test_atlas_file_transport import RTL,FIELDS,IDLE,FENCED
from test_atlas_native_doc_witness_client import Io,READ,WRITE,CODE as CODE_PROOF,ROM
from test_atlas_file_store import load
from test_atlas_native_doc_jobs import Job
P=C.c_void_p
class LiveRTL(RTL):
 def __init__(self,cmd,case):
  super().__init__(cmd);self.case=case;self.host_id=0;self.word_index=0;self.last=None
 def op(self,op,a=0,b=0,c=0,d=0):
  if op==4:self.host_id=c
  if op==5 and a==2:self.word_index=0
  if op==7:
   if self.case=='bad-crc' and self.host_id==2 and self.word_index==61:a^=0x100
   self.word_index+=1
  self.p.stdin.write(f'{op:x} {a:x} {b:x} {c:x} {d:x}\n');self.p.stdin.flush()
  line=self.p.stdout.readline();assert line.startswith('R '),(line,self.p.stderr.read())
  fields=FIELDS+['adw','scope','event','pc','clocks','checks']
  vals=[int(v,16) for v in line.split()[1:]];assert len(vals)==len(fields),line
  self.last=dict(zip(fields,vals));self.count+=1
  return self.last
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--case',choices=('normal','save','job','bad-crc','witness-loss'));a=p.parse_args()
 opts=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True,writer_identity_candidate=True,writer_capture_candidate=True,writer_wire_candidate=True)
 raw,_,labels,_,_=build_rom(profile_source(a.font,True),**opts)
 assert hashlib.sha256(raw).hexdigest()==ROM;rom=struct.unpack('<90112H',raw)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);src=ROOT/'Software/tools';so=d/'live.so'
  subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-pthread','-I',str(src),*[str(src/x) for x in ('atlas_file_journal.c','atlas_file_rpc.c','atlas_file_durable.c','atlas_file_store.c','atlas_file_supervisor.c','atlas_document_capture.c','atlas_native_doc_wire.c','atlas_native_doc_route.c','atlas_native_doc_witness_client.c')],'-lcrypto','-o',str(so)],check=True)
  lib=bind(load(so))
  lib.atlas_sup_create.argtypes=[P,C.POINTER(Backend),C.POINTER(Transport),C.c_uint32];lib.atlas_sup_create.restype=P
  lib.atlas_sup_destroy.argtypes=[P];lib.atlas_sup_destroy.restype=None
  lib.atlas_sup_bind.argtypes=[P,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint16)]
  lib.atlas_sup_pump.argtypes=[P,C.c_uint64];lib.atlas_sup_finish.argtypes=[P]
  for x in ('bind','pump','finish'):getattr(lib,'atlas_sup_'+x).restype=C.c_int
  lib.atlas_native_doc_route_create.argtypes=[C.POINTER(C.c_uint8),C.POINTER(Provider)];lib.atlas_native_doc_route_create.restype=P
  lib.atlas_native_doc_route_attach.argtypes=[P,P];lib.atlas_native_doc_route_attach.restype=C.c_int
  lib.atlas_native_doc_route_take.argtypes=[P,C.POINTER(P),C.POINTER(Seal),C.POINTER(C.c_uint32)];lib.atlas_native_doc_route_take.restype=C.c_uint16
  lib.atlas_native_doc_route_save.argtypes=[P,C.c_char_p,C.c_int,C.c_uint64,C.POINTER(Result)];lib.atlas_native_doc_route_save.restype=C.c_uint16
  lib.atlas_native_doc_route_enable_jobs.argtypes=[P]
  lib.atlas_native_doc_job_select.argtypes=[P,C.c_uint64,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint32,C.c_char_p,C.c_int];lib.atlas_native_doc_job_select.restype=C.c_uint16
  lib.atlas_native_doc_job_run.argtypes=[P,C.c_uint64,C.c_uint64];lib.atlas_native_doc_job_run.restype=C.c_uint16
  lib.atlas_native_doc_job_result.argtypes=[P,C.c_uint64,C.POINTER(Job)];lib.atlas_native_doc_job_result.restype=C.c_uint16
  lib.atlas_native_doc_job_ack.argtypes=[P,C.c_uint64]
  lib.atlas_native_doc_route_destroy.argtypes=[P];lib.atlas_native_doc_route_destroy.restype=None
  lib.atlas_doc_witness_client_create.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint];lib.atlas_doc_witness_client_create.restype=P
  lib.atlas_doc_witness_client_provider.argtypes=[P,C.POINTER(Provider)];lib.atlas_doc_witness_client_provider.restype=C.c_int
  lib.atlas_doc_witness_client_destroy.argtypes=[P];lib.atlas_doc_witness_client_destroy.restype=None
  iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';exe=d/'rtl';top='tb_native_document_wire_live_cosim'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2005-sv','-s',top,'-o',str(exe),*[str(hw/x) for x in ('hack_cpu.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_file_guest_mmio.sv','atlas_file_transport.sv','atlas_file_grant_echo.sv','atlas_native_doc_wire_scope.sv','atlas_ne2000_cdc_mailbox.sv','atlas_native_doc_witness_cdc.sv','atlas_native_doc_witness_window.sv',top+'.sv')]],check=True)
  (d/'rom').write_text(''.join(f'{w:04x}\n' for w in rom))
  cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe),f'+rom={d/"rom"}',*(f'+{arg}={labels[label][1]}' for arg,label in [('entry','WRITER_GATE_ENTRY'),('done','WRITER_GATE_DONE'),('stop','WRITER_GATE_STOP'),('drain','DOCW_POST_SCRUB'),('timer','TIMER_ISR')])]
  pin=(C.c_uint8*32).from_buffer_copy(bytes.fromhex(PIN));tot=[0,0,0,0]
  def row(data):return ' '.join(f'{w:04x}' for w in data)+'\n'
  for name,text in [('normal',b'Atlas16 actual live RTL'),('save',b'Native CPU durable SAVE'),('job',b'Exact destination job'),('bad-crc',b'CRC fault'),('witness-loss',b'Witness fault')]:
   if a.case and a.case!=name:continue
   m=harness(expected_image(),rom,labels)
   for k in text:edit(m,k)
   bank=m.ram[2806];mode=m.ram[2805];flags=mode+4*bank;state=m.banks[208+bank]
   assert state[0]==len(text) and bytes(state[64:64+len(text)])==text
   fixture=d/(name+'.fixture');fixture.write_text(f'{m.sel} {bank} {mode} {len(text)}\n'+row(m.ram)+row(m.banks[208])+row(m.banks[209]))
   actual=LiveRTL(cmd+[f'+fixture={fixture}'],name);c=Scenario(lib,d/name,actual)
   g=Ingress(c.boot,1,m.ram[3610]);r=rcp(c.old.receipt);c.g=g;c.a.allow(g,c.old.receipt)
   queries=[];callback_errors=[];checks=0
   @READ
   def read(_,off,out):
    try:
     if name=='witness-loss' and off==8 and len(queries)==3:return -1
     out[0]=actual.op(16,off)['adw'];return 0
    except Exception as e:callback_errors.append(e);return -1
   @WRITE
   def write(_,off,v):
    try:
     if off==2:queries.append(v)
     actual.op(17,off,v);return 0
    except Exception as e:callback_errors.append(e);return -1
   @CODE_PROOF
   def code(_,rp,wp):
    return int(bytes(rp[:32])==hashlib.sha256(raw).digest() and bytes(wp[:32])==hashlib.sha256(struct.pack('<1480H',*m.ram[14752:16232])).digest() and c.a.enabled)
   io=Io(None,read,write,code);client=lib.atlas_doc_witness_client_create(C.byref(io),C.byref(c.a.transport),C.byref(g),C.byref(r),256);assert client
   provider=Provider();assert lib.atlas_doc_witness_client_provider(client,C.byref(provider))==0
   route=lib.atlas_native_doc_route_create(pin,C.byref(provider));assert route
   if name=='job':assert lib.atlas_native_doc_route_enable_jobs(route)==OK
   assert lib.atlas_native_doc_route_attach(route,c.s)==OK
   try:
    assert c.finish()==OK;e=C.c_uint32();why=C.c_uint16();assert lib.atlas_sup_bind(c.s,C.byref(g),C.byref(r),0,C.byref(e),C.byref(why))==OK
    if name=='job':assert lib.atlas_native_doc_job_select(route,17,C.byref(g),C.byref(r),e.value,1,b'LIVE.TXT',0)==0
    actual.op(15,e.value)
    for j in range(3 if name in ('normal','save','job') else 2):
     v=actual.op(14);assert v['event']==1 and v['scope']==(2 if j==2 else 1),(name,v)
     c.a.reads.clear();c.a.writes.clear();pump=c.pump();want=FAULT if name=='witness-loss' and j==1 else OK
     assert pump==want,(name,j,pump,c.a.errors,callback_errors,actual.last)
     payload=text.ljust(1024,b'\0')[j*512:(j+1)*512] if j<2 else bytes(512)
     assert bytes(c.a.reads)==frame(g,e.value,1,flags,len(text),512*j,payload,1 if j<2 else 2)
     checks+=282
     if want==OK:
      reply(bytes(c.a.writes),g,e.value,1,flags,len(text),512 if j==0 else 1024,j+1,bytes(32) if j==0 else md(text),1 if j<2 else 2,r)
      checks+=62
    v=actual.op(14)
    if name in ('normal','save','job'):
     assert v['event']==2 and v['scope']==4 and v['state']==IDLE,(name,v)
     cap=P();seal=Seal();ver=C.c_uint32(99)
     if name=='job':
      assert lib.atlas_native_doc_job_run(route,17,4)==CODE['INCOMPLETE'] and c.store.read()==c.old and c.j.snapshot()['phase']==0
     elif name=='save':
      result=Result();assert lib.atlas_native_doc_route_save(route,b'LIVE.TXT',0,4,C.byref(result))==CODE['INCOMPLETE'] and c.store.read()==c.old and c.j.snapshot()['phase']==0
     else:assert lib.atlas_native_doc_route_take(route,C.byref(cap),C.byref(seal),C.byref(ver))==CODE['INCOMPLETE'] and not cap and ver.value==99
     v=actual.op(14);assert v['event']==3 and v['scope']==3 and v['checks']==910,(name,v)
     if name=='job':
      assert lib.atlas_native_doc_job_run(route,17,10)==0
      job=Job();assert lib.atlas_native_doc_job_result(route,17,C.byref(job))==0 and job.id==17 and job.version==1 and job.epoch==e.value and job.name==b'LIVE.TXT' and job.result.outcome==OUT['COMMITTED']
      assert c.store.read().image==build_image({'OLD.TXT':b'a','LIVE.TXT':text}) and pyr(job.result.receipt)==c.store.read().receipt
      assert c.j.snapshot()['phase']==2 and c.j.snapshot()['digest']==md(text)
      assert lib.atlas_native_doc_job_run(route,17,11)==CODE['TERMINAL'] and c.store.read().receipt.generation==1
      checks+=len(text)+10
     elif name=='save':
      result=Result();assert lib.atlas_native_doc_route_save(route,b'LIVE.TXT',0,10,C.byref(result))==0 and result.outcome==OUT['COMMITTED']
      assert c.store.read().image==build_image({'OLD.TXT':b'a','LIVE.TXT':text}) and pyr(result.receipt)==c.store.read().receipt
      assert c.j.snapshot()['phase']==2 and c.j.snapshot()['digest']==md(text)
      assert lib.atlas_native_doc_route_save(route,b'REPLAY.TXT',0,11,C.byref(result))!=0 and c.store.read().receipt.generation==1
      checks+=len(text)+6
     else:
      assert lib.atlas_native_doc_route_take(route,C.byref(cap),C.byref(seal),C.byref(ver))==CODE['OK'] and ver.value==1 and seal.length==len(text)
      buf=C.create_string_buffer(seal.length);assert lib.atlas_doc_capture_read(cap,C.byref(g),C.byref(r),seal.snapshot,0,buf,seal.length)==0 and bytes(buf)==text
      lib.atlas_doc_capture_close(cap);checks+=len(text)
    else:
     assert v['event']==4 and v['scope']==0 and v['state']==FENCED and v['checks']==910,(name,v)
     cap=P();seal=Seal();ver=C.c_uint32(99);codev=lib.atlas_native_doc_route_take(route,C.byref(cap),C.byref(seal),C.byref(ver));assert codev in (CODE['STALE_GRANT'],CODE['INCOMPLETE']) and not cap and ver.value==99
    assert (c.store.read()!=c.old if name in ('save','job') else c.store.read()==c.old) and not callback_errors and not c.a.errors
    assert queries==list(range(1,len(queries)+1)),queries
    if name=='job':assert lib.atlas_native_doc_job_ack(route,17)==OK and c.j.snapshot()['phase']==0
    else:assert c.finish()==OK
    tot[0]+=v['clocks'];tot[1]+=v['checks']+checks;tot[2]+=len(queries);tot[3]+=1
    print('PASS actual CPU/guest+ADW1+C',name,v['clocks'],'clocks',v['checks']+checks,'checks',len(queries),'coherent queries',flush=True)
   finally:
    c.close();lib.atlas_native_doc_route_destroy(route);lib.atlas_doc_witness_client_destroy(client)
  print('PASS live RTL/C actual native document cases',tot[3],'clocks',tot[0],'checks',tot[1],'queries',tot[2])
if __name__=='__main__':main()

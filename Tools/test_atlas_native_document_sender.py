"""Actual linked native ADC1 emitter/ADR1 verifier -> real RTL mailbox
and real C capture supervisor. Native MMIO frontend and authoritative
PC/owner/echo observation are instruction-model fixtures; no physical IO.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile,zlib
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_native_writer_gate import harness
from test_atlas_native_document_lease import drive,edit,scrubbed
from atlas_native_writer_identity import expected_image,PIN
from atlas_native_document_lease import VLO as CVLO,VHI as CVHI,FREEZE,MARK
from atlas_native_document_sender import OP,OFF,FLAGS,LENGTH,VLO,VHI,SCRATCH
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT
from test_atlas_native_doc_wire import Observe,Provider,frame,reply
from test_atlas_document_capture import Seal,bind
from test_atlas_file_rpc import ROOT,Rcp,Ingress,CODE,rcp,decode,req,md,BEGIN,CHUNK,COMMIT,RELEASE,build_image
from test_atlas_file_supervisor import Scenario,Backend,Transport,OK,WAIT,FAULT,DENIED
from test_atlas_file_transport import RTL,IDLE,FILL,QUEUED,READY
from test_atlas_file_store import load
P=C.c_void_p

def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--case');p.add_argument('--adw1',action='store_true');p.add_argument('--retire-trace',type=Path);p.add_argument('--mutation',choices=('bad-flags','drop-response-crc','drop-response-version','early-ack','skip-release','bad-payload-offset'));a=p.parse_args()
 opts=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True,writer_identity_candidate=True,writer_capture_candidate=True,writer_wire_candidate=True)
 if a.retire_trace and (a.case not in ('normal','echo-loss','crc-reply','semantic-reply','release-reply') or a.mutation):p.error('trace requires one exact normal or fault case')
 if a.adw1 and (a.mutation or a.retire_trace):p.error('ADW1 composition requires exact ROM without separate trace mode')
 src_text=profile_source(a.font,True)
 old,_,oldlabels,_,_=build_rom(src_text,**{**opts,'writer_wire_candidate':False})
 if a.mutation:
  import atlas_native_document_sender as sender
  from atlas_dos_metadata import check_ne,branch_equal,label,jump
  orig=sender.transform
  def mutated(*args):
   h,b=orig(*args)
   def once(x,y):
    nonlocal b
    assert b.count(x)==1,(a.mutation,x,b.count(x));b=b.replace(x,y,1)
   if a.mutation=='bad-flags':once(f'@{sender.BANK}\nD=M\nD=D+M\nD=D+M\nD=D+M\n@{sender.MODE}',f'@{sender.BANK}\nD=M\nD=D+M\nD=D+M\n@{sender.MODE}')
   if a.mutation=='drop-response-crc':
    from pathlib import Path
    t=(sender.ROOT/'Tools/atlas_file_guest_receipt.asm').read_text();crc=sender.retag(t[t.index('(CRC_INIT)'):],'DOCW_RSP_')
    once(crc,'')
   if a.mutation=='drop-response-version':once(branch_equal(4392,VLO,sender.FAIL),'')
   if a.mutation=='early-ack':once(label('DOCW_RSP_VERIFIED'),label('DOCW_RSP_VERIFIED')+'@3\nD=A\n@26304\nM=D\n')
   if a.mutation=='skip-release':once('@DOCW_RELEASE\nD;JEQ\n','@DOCW_POST_SCRUB\nD;JEQ\n')
   if a.mutation=='bad-payload-offset':once('@5756\nD=A\n@4517\nM=D\n','@5500\nD=A\n@4517\nM=D\n')
   return h,b
  sender.transform=mutated
 raw,_,labels,budget,_=build_rom(src_text,**opts);rom=struct.unpack('<90112H',raw)
 if not a.mutation:
  assert hashlib.sha256(raw).hexdigest()=='e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7'
 oldrom=struct.unpack('<90112H',old)
 x=harness(expected_image(),oldrom,oldlabels);y=harness(expected_image(),rom,labels)
 for k in (65,66,8,10,67,68):assert edit(x,k)==edit(y,k) and x.banks==y.banks
 print('PASS ordinary Writer events exactly same retirement counts and bank state',flush=True)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);src=ROOT/'Software/tools';so=d/'route.so';subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-pthread','-I',str(src),*[str(src/x) for x in ('atlas_file_journal.c','atlas_file_rpc.c','atlas_file_durable.c','atlas_file_store.c','atlas_file_supervisor.c','atlas_document_capture.c','atlas_native_doc_wire.c','atlas_native_doc_route.c','atlas_native_doc_witness_client.c')],'-lcrypto','-o',str(so)],check=True)
  lib=bind(load(so));lib.atlas_sup_create.argtypes=[P,C.POINTER(Backend),C.POINTER(Transport),C.c_uint32];lib.atlas_sup_create.restype=P;lib.atlas_sup_destroy.argtypes=[P];lib.atlas_sup_destroy.restype=None;lib.atlas_sup_bind.argtypes=[P,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint16)];lib.atlas_sup_pump.argtypes=[P,C.c_uint64];lib.atlas_sup_finish.argtypes=[P]
  for x in ('bind','pump','finish'):getattr(lib,'atlas_sup_'+x).restype=C.c_int
  lib.atlas_native_doc_route_create.argtypes=[C.POINTER(C.c_uint8),C.POINTER(Provider)];lib.atlas_native_doc_route_create.restype=P;lib.atlas_native_doc_route_attach.argtypes=[P,P];lib.atlas_native_doc_route_attach.restype=C.c_int;lib.atlas_native_doc_route_take.argtypes=[P,C.POINTER(P),C.POINTER(Seal),C.POINTER(C.c_uint32)];lib.atlas_native_doc_route_take.restype=C.c_uint16;lib.atlas_native_doc_route_destroy.argtypes=[P];lib.atlas_native_doc_route_destroy.restype=None
  iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';exe=d/'rtl';subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(hw/'atlas_file_transport.sv'),str(hw/'tb_atlas_file_transport_cosim.sv')],check=True)
  cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)];witness_cmd=None
  if a.adw1:
   from atlas_native_doc_witness_fixture import ModelWitness
   witness_exe=d/'witness';subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_native_doc_witness_window_cosim','-o',str(witness_exe),*[str(hw/x) for x in ('atlas_ne2000_cdc_mailbox.sv','atlas_native_doc_witness_cdc.sv','atlas_native_doc_witness_window.sv','tb_atlas_native_doc_witness_window_cosim.sv')]],check=True)
   witness_cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(witness_exe)]
  pin=(C.c_uint8*32).from_buffer_copy(bytes.fromhex(PIN))
  class Case:
   def __init__(self,name,text):
    self.name=name;self.text=text;self.c=Scenario(lib,d/name,RTL(cmd));self.m=harness(expected_image(),rom,labels);self.g=Ingress(self.c.boot,1,self.m.ram[3610]);self.r=rcp(self.c.old.receipt);self.c.g=self.g;self.c.a.allow(self.g,self.c.old.receipt);self.frames=[];self.replies=[];self.words=[];self.latch=None;self.acks=0;self.reqs=0;self.pumps=0;self.echo_reads=0;self.hword=0;self.actual_rtl=self.c.a.rtl.op
    @Observe
    def observe(_,o):
     m=self.m;r=o.contents.record;r.ingress=Ingress(self.g.boot,self.g.lease,m.ram[3610]);r.receipt=rcp(self.c.store.read().receipt);r.writer_digest[:]=hashlib.sha256(struct.pack('<1480H',*m.ram[14752:16232])).digest()
     r.version=m.ram[CVLO]+(m.ram[CVHI]<<16);r.active_mode=m.ram[2805];r.active_bank=m.ram[2806];r.marker=m.ram[MARK];r.frozen=m.ram[FREEZE];r.exclusive=int(m.ram[GATE_BUSY]==10 and m.ram[EVENT]==22)
     r.length=m.ram[3739];r.owner=m.ram[3740];r.mode=m.ram[3743];r.bank=m.ram[3744];r.scrubbed=int(not r.marker and not r.frozen and not any(m.ram[5500:6012]));scope=0
     if m.sel==5 and labels['DOCW_TRANSPORT_BEGIN'][1]<=m.pc<labels['DOCW_TRANSPORT_END'][1]:scope=1 if m.ram[OP]==1 else 2 if m.ram[OP]==2 else 0
     if m.pc==labels['WRITER_GATE_DONE'][1] and m.d==1 and not r.exclusive:scope=3
     o.contents.scope=scope
     return 0
    self.cb=observe;self.p=Provider(None,self.cb);self.witness=None
    if a.adw1:
     self.witness=ModelWitness(self,lib,witness_cmd,raw,labels);self.p=self.witness.provider
    self.route=lib.atlas_native_doc_route_create(pin,C.byref(self.p));assert self.route and lib.atlas_native_doc_route_attach(self.route,self.c.s)==OK
    assert self.c.finish()==OK;e=C.c_uint32();code=C.c_uint16();assert lib.atlas_sup_bind(self.c.s,C.byref(self.g),C.byref(self.r),0,C.byref(e),C.byref(code))==OK;self.ep=e.value
    self.orig_read=self.m.read;self.orig_write=self.m.write;self.m.read=self.read;self.m.write=self.write
    for k in text:edit(self.m,k)
    self.selector=self.m.sel;self.bank=self.m.data_sel
   def afw(self,op,**kw):
    raw=req(op,boot=self.g.boot,epoch=self.ep,owner=self.g.owner,**kw)
    self.c.a.reads.clear();self.c.a.writes.clear();r=self.actual_rtl(10);assert r['state']==IDLE
    assert self.c.a.rtl.fill(raw)['req'];assert self.c.pump()==OK
    assert bytes(self.c.a.reads)==raw
    got=b''.join(struct.pack('<H',self.actual_rtl(3)['cdata']) for _ in range(62));assert got==self.c.a.writes
    assert self.actual_rtl(1,3)['state']==IDLE
    return decode(got)
   def expected_frame(self):
    m=self.m;ver=m.ram[CVLO]+(m.ram[CVHI]<<16);off=m.ram[OFF];flags=m.ram[2805]+4*m.ram[2806];payload=self.text.ljust(1024,b'\0')[off:off+512] if m.ram[OP]==1 else bytes(512)
    return frame(self.g,self.ep,ver,flags,len(self.text),off,payload,m.ram[OP])
   def read(self,a):
    a&=32767;m=self.m
    if 26320<=a<26328:
     assert m.sel==5 and labels['DOCW_ECHO_BEGIN'][1]<=m.pc<labels['DOCW_ECHO_END'][1] and m.ram[MARK]==1 and m.ram[GATE_BUSY]==10
     self.echo_reads+=1;vals=(1,self.g.owner,*struct.unpack('<4H',struct.pack('<Q',self.g.boot)),*struct.unpack('<2H',struct.pack('<I',self.ep)))
     return vals[a-26320]^(1 if self.name=='echo-loss' and self.echo_reads==9 else 0)
    if a==26305:
     r=self.actual_rtl(10)
     if r['state']==QUEUED:
      self.pumps+=1;self.c.a.reads.clear();self.c.a.writes.clear()
      # Full frame native bytes have already been submitted on real RTL.
      if self.name in ('crc-reply','semantic-reply','release-reply') and self.pumps==(3 if self.name=='release-reply' else 2):
       self.hword=0
       # Change the transport's host reply data, not the C response.
       original=self.actual_rtl
       if self.name=='semantic-reply':
        # Valid CRC but wrong native version; independent oracle builds exact response.
        v=m.ram[CVLO]+(m.ram[CVHI]<<16);f=m.ram[2805]+4*m.ram[2806];dig=md(self.text)
        z=struct.pack('<4sBBHQIHBBIIIQI32s40s',b'ADR1',1,1,0,self.g.boot,self.ep,self.g.owner,2,f,v,1024,len(self.text),self.r.generation,self.r.sectors,dig,bytes(40));assert len(z)==120
        changed=bytearray(z);changed[24]^=1;changed+=struct.pack('<I',zlib.crc32(changed));mutated=struct.unpack('<62H',changed)
       def alter(op,a=0,b=0,c=0):
        if op==7:
         idx=self.hword;self.hword+=1
         if self.name in ('crc-reply','release-reply') and idx==24:a^=1
         elif self.name=='semantic-reply':a=mutated[idx]
        return original(op,a,b,c)
       self.c.a.rtl.op=alter
      pump=self.c.pump()
      self.c.a.rtl.op=self.actual_rtl
      if self.name=='witness-read-loss' and self.pumps==2:
       assert pump==FAULT and self.c.store.read()==self.c.old
       r=self.actual_rtl(10);assert r['state']==6 and not r['armed']
      else:
       assert pump==OK
       assert bytes(self.c.a.reads)==self.frames[-1];self.replies.append(bytes(self.c.a.writes));r=self.actual_rtl(10)
     return (8 if r['armed'] else 0)+r['state']+(16 if self.latch is not None else 0)
    if a==26309:return self.actual_rtl(10)['cwords']
    if a==26308:assert self.latch is not None;w=self.latch;self.latch=None;return w
    return self.orig_read(a)
   def write(self,a,v):
    a&=32767;v&=65535
    if a==26304:
     if v==1:self.words=[]
     if v==2:
      assert len(self.words)==282;raw=struct.pack('<282H',*self.words);expected=self.expected_frame();assert raw==expected,('frame mismatch',self.name,self.reqs,next((i for i,(x,y) in enumerate(zip(raw,expected)) if x!=y),None),raw[:48].hex(),expected[:48].hex());self.frames.append(raw);self.reqs+=1
     if v==3:assert self.latch is None;self.acks+=1
     self.actual_rtl(1,v);return
    if a==26306:self.words.append(v);r=self.actual_rtl(2,v);assert not r['crej'];return
    if a==26307:assert v==0 and self.latch is None;r=self.actual_rtl(3);assert r['cvalid'] and not r['crej'];self.latch=r['cdata'];return
    return self.orig_write(a,v)
   def finish(self):
    self.m.read=self.orig_read;self.m.write=self.orig_write;self.c.a.rtl.op=self.actual_rtl;self.c.close();lib.atlas_native_doc_route_destroy(self.route)
    if self.witness:
     print('ADW1 actual RTL coherent queries',len(self.witness.queries),flush=True);self.witness.close()
  cases=[('normal',b'Atlas16 wire'),('empty',b''),('odd',b'A'),('cross-block',b'ABCD'*128+b'Z'),('echo-loss',b'E'),('crc-reply',b'C'),('semantic-reply',b'M'),('release-reply',b'R')]
  if a.adw1:cases.extend([('witness-read-loss',b'Q'),('witness-drain-loss',b'D')])
  for name,text in cases:
   if a.case and a.case!=name:continue
   c=Case(name,text);trace=None
   if a.retire_trace:
    from atlas_native_doc_scope_trace import Trace
    trace=Trace(c,a.retire_trace)
   try:
    good=name not in ('echo-loss','crc-reply','semantic-reply','release-reply','witness-read-loss')
    def start_capture():
     if c.witness and good:
      c.witness.delivered=None
      z,part=drive(c.m,'WRITER_GATE_ENTRY',('DOCW_POST_SCRUB','WRITER_GATE_STOP','FAIL'),limit=3000000)
      assert z=='DOCW_POST_SCRUB',(name,z)
      cap=P();seal=Seal();ver=C.c_uint32(99)
      code=lib.atlas_native_doc_route_take(c.route,C.byref(cap),C.byref(seal),C.byref(ver))
      assert code==CODE['STALE_GRANT' if name=='witness-drain-loss' else 'INCOMPLETE'] and not cap and ver.value==99
      z,tail=drive(c.m,None,('WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'),limit=3000000)
      return z,part+tail
     return drive(c.m,'WRITER_GATE_ENTRY',('WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'),limit=3000000)
    ret,cycles=start_capture()
    if name in ('echo-loss','crc-reply','semantic-reply','release-reply','witness-read-loss'):
     assert ret=='WRITER_GATE_STOP' and c.reqs==(0 if name=='echo-loss' else 3 if name=='release-reply' else 2) and c.acks==(0 if name=='echo-loss' else 2 if name=='release-reply' else 1),(name,ret,c.reqs,c.acks);scrubbed(c.m);assert not any(c.m.ram[x] for x in SCRATCH) and c.c.store.read()==c.c.old
     if trace:trace.retire_stop()
     assert c.c.finish()==OK;print('PASS native failed closed',name,cycles,c.reqs,c.acks,flush=True)
    else:
     assert ret=='WRITER_GATE_DONE' and c.m.d==1 and c.m.sel==c.selector and c.m.data_sel==c.bank and c.reqs==c.acks==3,(name,ret,c.m.d,c.reqs,c.acks);scrubbed(c.m);assert not any(c.m.ram[x] for x in SCRATCH)
     for j,out in enumerate(c.replies):reply(out,c.g,c.ep,1,c.frames[j][6],len(text),512 if j==0 else 1024,j+1,bytes(32) if j==0 else md(text),1 if j<2 else 2,c.r)
     if c.witness:c.witness.retire_delivery()
     if name=='witness-drain-loss':
      cap=P();seal=Seal();ver=C.c_uint32(99)
      assert lib.atlas_native_doc_route_take(c.route,C.byref(cap),C.byref(seal),C.byref(ver))==CODE['STALE_GRANT'] and not cap and ver.value==99 and c.c.store.read()==c.c.old
      assert c.c.finish()==OK;print('PASS failed ADW1 drain observation permanently prevents capture despite native return',flush=True)
      continue
     cap=P();seal=Seal();ver=C.c_uint32();assert lib.atlas_native_doc_route_take(c.route,C.byref(cap),C.byref(seal),C.byref(ver))==CODE['OK'] and ver.value==1 and seal.length==len(text)
     if text:
      got=bytearray()
      for off in range(0,seal.length,512):
       n=min(512,seal.length-off);buf=C.create_string_buffer(n);assert lib.atlas_doc_capture_read(cap,C.byref(c.g),C.byref(c.r),seal.snapshot,off,buf,n)==0;got.extend(bytes(buf))
      assert got==text
     lib.atlas_doc_capture_close(cap)
     if trace:trace.retire_return()
     if name=='normal':
      edit(c.m,33);c.text+=b'!';z,n=start_capture()
      assert z=='WRITER_GATE_DONE' and c.reqs==c.acks==6 and c.m.d==1;scrubbed(c.m);assert not any(c.m.ram[x] for x in SCRATCH)
      for j,out in enumerate(c.replies[3:]):reply(out,c.g,c.ep,2,c.frames[j+3][6],len(c.text),512 if j==0 else 1024,j+1,bytes(32) if j==0 else md(c.text),1 if j<2 else 2,c.r)
      if c.witness:c.witness.retire_delivery()
      cap=P();seal=Seal();ver=C.c_uint32();assert lib.atlas_native_doc_route_take(c.route,C.byref(cap),C.byref(seal),C.byref(ver))==CODE['OK'] and ver.value==2
      buf=C.create_string_buffer(seal.length);assert lib.atlas_doc_capture_read(cap,C.byref(c.g),C.byref(c.r),seal.snapshot,0,buf,seal.length)==0 and bytes(buf)==c.text
      detached=bytes(buf)
      lib.atlas_doc_capture_close(cap)
      if trace:trace.retire_return()
      print('PASS two real native captures on same host grant; second retirements',n,flush=True)
     if a.adw1 and name=='normal':
      # Actual same C supervisor/AFSB/FWR path, after the detached native
      # immutable document has cleared the private route. No Python
      # persistence or physical disk, and no guest SAVE ABI claim.
      b=c.afw(BEGIN,name=b'DOC.TXT',offset=len(detached),payload=md(detached));assert b['code']=='OK';tx=b['txid']
      assert c.afw(CHUNK,txid=tx,payload=detached)['code']=='OK'
      assert c.afw(COMMIT,txid=tx)['outcome']=='COMMITTED'
      assert c.afw(RELEASE,txid=tx)['code']=='OK'
      assert c.c.store.read().image==build_image({'OLD.TXT':b'a','DOC.TXT':c.text})
      print('PASS detached actual native ADW1-witnessed bytes saved by same C FWR supervisor and actual RTL mailbox',flush=True)
     else:assert c.c.store.read()==c.c.old
     assert c.c.finish()==OK
     print('PASS actual native wire sender',name,'frames',c.reqs,'acks',c.acks,'retires',cycles,flush=True)
   finally:
    if trace:trace.close()
    c.finish()
 print('PASS exact linked native sender ROM',hashlib.sha256(raw).hexdigest(),'common',budget['common_linked_words'],'page5',budget['page5_words'],'page6',budget['page6_words'])
if __name__=='__main__':main()

"""Actual native C store + journal + RPC x86 vs ARMv7 Cortex-A9 QEMU.
No Python backend callbacks. Python only provisions synthetic images,
drives trusted test protocol, reads independent oracle and verifies outcomes.
"""
import argparse,dataclasses,errno,hashlib,json,os,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,parse_image,req,decode,md,CODE,PHASE,BEGIN,CHUNK,COMMIT,RELEASE,STATUS,ABORT
from test_atlas_file_rpc_arm import ph,unph
from test_atlas_file_journal import decode as journal_decode,CLEAR,PENDING,RESOLVED,OK,PRIOR,PROPOSED,OTHER,FENCE
class Native:
 def __init__(self,cmd,root,create):
  self.p=subprocess.Popen([*cmd,str(root/'journal'),str(root/'store'),str(int(create))],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
  self.root=root;self.boot=0;self.lease=1;self.owner=1;self.epoch=0
  b=self.response_state();self.boot=b['boot']
 def write(self,b):
  v=memoryview(b)
  while v:
   k=self.p.stdin.write(v);assert k;v=v[k:]
  self.p.stdin.flush()
 def read(self,n):
  b=bytearray()
  while len(b)<n:
   q=self.p.stdout.read(n-len(b))
   if not q:raise EOFError((self.p.wait(30),self.p.stderr.read().decode(errors='replace')))
   b+=q
  return bytes(b)
 def tag(self,x):assert self.read(1)==x
 def response_state(self):
  self.tag(b'j');c,boot,serial,phase,outcome=struct.unpack('<HQQBB',self.read(20));assert c==OK
  d=journal_decode((self.root/'journal/EPOCH.AEJ').read_bytes());assert (d['boot'],d['serial'],d['phase'],d['outcome'])==(boot,serial,phase,outcome)
  return d
 def state(self):self.write(b'J');return self.response_state()
 def ingress(self,boot=None,lease=None,owner=None):
  return struct.pack('<QQH',self.boot if boot is None else boot,self.lease if lease is None else lease,self.owner if owner is None else owner)
 def bind(self,prior,*,lease=None,boot=None,expected='OK'):
  if lease is not None:self.lease=lease
  self.write(b'B'+self.ingress(boot=boot)+struct.pack('<Q',0)+ph(prior));self.tag(b'b');c,e=struct.unpack('<HI',self.read(6));assert c==CODE[expected],(c,expected)
  if not c:self.epoch=e
 def wire(self,op,**kw):return req(op,**({'boot':self.boot,'epoch':self.epoch,'owner':self.owner}|kw))
 def raw(self,b,ingress=None):
  self.write(b'X'+(self.ingress() if ingress is None else ingress)+struct.pack('<QI',0,len(b))+b);self.tag(b'x');return self.read(124)
 def finish(self,drained=True,startup=False,expected=0):
  flags=(2 if drained else 0)|(0 if startup else 1);self.write(b'D'+bytes([flags])+(b'' if startup else self.ingress()));self.tag(b'd')
  c=struct.unpack('<H',self.read(2))[0];assert c==expected,(c,expected)
 def recover(self):
  self.write(b'V');self.tag(b'v');c,k=struct.unpack('<HB',self.read(3));r=self.read(102);return c,k,unph(r) if any(r) else None
 def fault(self,phase=0,err=0,crash=0):
  self.write(b'F'+struct.pack('<BHBB',phase,err,crash,0));self.tag(b'f')
 def stop(self):
  self.write(b'Q');out,err=self.p.communicate(timeout=60);assert self.p.returncode==0,(out,err)
 def abort(self):
  if self.p.poll() is None:self.p.kill();self.p.wait()
def scenario(cmd,media,root):
 root.mkdir();(root/'journal').mkdir(mode=0o700);store=GenerationStore.initialize(root/'store',build_image({'A.TXT':b'a','EMPTY.BIN':b''}))
 old=store.read();trace=hashlib.sha256();frames=0;states=[];processes=[];a=None
 def norm_receipt(r):
  return None if r is None else [r.generation,r.sectors,r.sha256]
 def checkpoint(label):
  d=a.state();states.append(dict(label=label,**{k:d[k] for k in ('boot','serial','origin','lease','owner','phase','outcome','length')},name=d['name'].decode(),digest=d['digest'].hex(),prior=norm_receipt(d['prior']),proposed=norm_receipt(d['proposed']),observed=norm_receipt(d['observed'])))
  return d
 def open_process(create):
  nonlocal a
  a=Native(cmd,root,create);processes.append(a);return a
 def call(op=None,*,packet=None,expected='OK',outcome=None,ingress=None,**kw):
  nonlocal frames
  raw=a.raw(a.wire(op,**kw) if packet is None else packet,ingress);trace.update(raw);frames+=1
  d=decode(raw);assert d['code']==expected,(d,expected)
  if outcome:assert d['outcome']==outcome,d
  return d
 def fill(name,data,replace=False):
  t=call(BEGIN,name=name.encode(),offset=len(data),payload=md(data),flags=int(replace))['txid']
  for i in range(0,len(data),512):
   p=a.wire(CHUNK,txid=t,offset=i,payload=data[i:i+512]);d=call(packet=p);assert d['got']==min(i+512,len(data))
   if i%131072==0:assert call(packet=p)==d
  return t
 def crash_commit(t,phase):
  a.fault(crash=PHASE[phase]);p=a.wire(COMMIT,txid=t)
  try:a.raw(p);raise AssertionError('missing process cutover')
  except EOFError as e:assert e.args[0][0]==84,e
 try:
  open_process(True);assert checkpoint('initial')['phase']==CLEAR
  a.bind(old.receipt)
  data=bytes(range(256))*16384
  # The independent production C read provider pins old data through C save.
  reader=subprocess.Popen([*media,str(store.root/old.receipt.image_name)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  try:
   assert reader.stdout.readline()==b'READY\n'
   t=fill('BIG.BIN',data)
   p=bytearray(a.wire(COMMIT,txid=t));p[-1]^=1
   call(packet=bytes(p),expected='BAD_FRAME')
   call(COMMIT,txid=t,expected='STALE_GRANT',ingress=a.ingress(lease=2))
   assert checkpoint('staged-none')['phase']==CLEAR
   r=call(COMMIT,txid=t,outcome='COMMITTED');assert call(COMMIT,txid=t,outcome='COMMITTED')==r
   new=store.read();assert new.image==build_image({'A.TXT':b'a','EMPTY.BIN':b'','BIG.BIN':data})
   assert checkpoint('after-big')['observed']==new.receipt
   assert store.read_retained(old.receipt)==old
   got,err=reader.communicate((str(store.root/new.receipt.image_name)+'\n').encode(),timeout=90)
   assert reader.returncode==0,err
   assert got==old.image+new.image+old.image
  finally:
   if reader.poll() is None:reader.kill();reader.wait()
  call(RELEASE,txid=t);a.finish(drained=False,expected=FENCE);assert checkpoint('guest-release-not-drain')['phase']==RESOLVED
  a.finish();assert checkpoint('drained')['phase']==CLEAR
  a.bind(new.receipt,lease=1,expected='STALE_GRANT')
  a.bind(old.receipt,lease=2,expected='STALE_GENERATION')
  a.bind(new.receipt,lease=3)
  t=fill('UNKNOWN.TXT',b'changed');a.fault(phase=PHASE['pointer-replaced'],err=errno.EIO)
  r=call(COMMIT,txid=t,expected='IO',outcome='UNKNOWN');assert call(COMMIT,txid=t,expected='IO',outcome='UNKNOWN')==r
  current=store.read();d=checkpoint('unknown');assert d['phase']==PENDING and d['proposed']==current.receipt
  call(RELEASE,txid=t,expected='UNCERTAIN');a.finish(expected=FENCE);a.fault()
  assert a.recover()==(OK,PROPOSED,current.receipt);a.finish();assert checkpoint('recovered')['phase']==CLEAR
  for i,phase in enumerate(('pointer-commit','pointer-replaced','pointer-dir-synced')):
   before=store.read()
   a.bind(before.receipt,lease=10+i if a.boot==1 else 1)
   t=fill(f'CRASH{i}.TXT',bytes([i])*513);crash_commit(t,phase)
   actual=store.read();changed=phase!='pointer-commit';assert (actual.receipt!=before.receipt)==changed
   d=journal_decode((root/'journal/EPOCH.AEJ').read_bytes());assert d['phase']==PENDING and d['prior']==before.receipt and d['proposed'] is not None
   prior_boot=d['boot'];open_process(False);assert a.boot==prior_boot+1
   a.bind(actual.receipt,boot=prior_boot,expected='UNCERTAIN')
   assert a.recover()==(OK,PROPOSED if changed else PRIOR,actual.receipt)
   checkpoint(f'crash-{phase}-observed');a.finish(startup=True)
   assert checkpoint(f'crash-{phase}-drained')['phase']==CLEAR
   a.bind(actual.receipt,boot=prior_boot,expected='STALE_GRANT')
  current=store.read();a.bind(current.receipt)
  t=fill('A.TXT',b'a',replace=True);r=call(COMMIT,txid=t,outcome='COMMITTED');assert store.read()==current
  a.finish();checkpoint('noop-drained')
  contents={e.name:e.data for e in parse_image(store.read().image).entries}
  assert contents=={'A.TXT':b'a','EMPTY.BIN':b'','BIG.BIN':data,'UNKNOWN.TXT':b'changed','CRASH1.TXT':bytes([1])*513,'CRASH2.TXT':bytes([2])*513}
  assert store.read_retained(old.receipt)==old
  final=store.read();a.stop()
  return dict(wire_frames=frames,wire_sha256=trace.hexdigest(),final_image_sha256=final.receipt.sha256,final_generation=final.receipt.generation,
       old_new_old_bytes=len(got),payload_bytes=len(data),crash_cases=3,original_generation_retained=True,journal_states=states)
 finally:
  for x in processes:x.abort()
def main():
 p=argparse.ArgumentParser();p.add_argument('--cc',required=True);p.add_argument('--qemu-arm',required=True);p.add_argument('--sysroot',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--sanitize-host',action='store_true');a=p.parse_args()
 root=a.sysroot.resolve();env=dict(os.environ,LD_LIBRARY_PATH=str(root/'usr/lib/x86_64-linux-gnu')+':'+os.environ.get('LD_LIBRARY_PATH',''))
 if a.sanitize_host:os.environ['ASAN_OPTIONS']='detect_leaks=0:halt_on_error=1';os.environ['UBSAN_OPTIONS']='halt_on_error=1'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-pthread','-I'+str(ROOT/'Software/tools')]
  arm=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','-static','-D_FILE_OFFSET_BITS=64','-D_TIME_BITS=64','-I'+str(root/'usr/include'),'-I'+str(root/'usr/include/arm-linux-gnueabihf'),'-L'+str(root/'usr/lib/arm-linux-gnueabihf')]
  sanitize=['-fsanitize=address,undefined','-fno-omit-frame-pointer','-O1','-no-pie'] if a.sanitize_host else []
  files=[ROOT/'Tools/atlas_file_store_process_fixture.c',*[ROOT/'Software/tools'/n for n in ('atlas_file_store.c','atlas_file_durable.c','atlas_file_journal.c','atlas_file_rpc.c')]]
  media=[ROOT/'Tools/test_atlasfs_generation_media.c',ROOT/'Software/tools/atlas_disk_image.c']
  def build(cc,extra,target,sources,libs):
   subprocess.run([cc,*flags,*extra,*map(str,sources),*libs,'-o',str(target)],check=True,env=env)
  build('cc',sanitize,d/'host',files,['-lcrypto']);build(a.cc,arm,d/'arm',files,['-lcrypto','-ldl','-lz','-lzstd'])
  build('cc',sanitize,d/'host-media',media,[]);build(a.cc,arm,d/'arm-media',media,[])
  h=scenario([str(d/'host')],[str(d/'host-media')],d/'host-store');print('PASS x86 actual native store',h['wire_frames'],flush=True)
  q=scenario([a.qemu_arm,'-cpu','cortex-a9',str(d/'arm')],[a.qemu_arm,'-cpu','cortex-a9',str(d/'arm-media')],d/'arm-store');print('PASS ARM actual native store',q['wire_frames'],flush=True)
  assert h==q,(h,q)
  result=dict(host=h,arm_cortex_a9_qemu=q,exact_wire_and_image_bytes=True,canonical_receipt_semantics_equal=True,host_asan_ubsan=a.sanitize_host,physical_hps=False)
  print(json.dumps(result,indent=2))
  if a.report:a.report.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()

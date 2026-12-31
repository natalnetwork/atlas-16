"""Actual Hack CPU retired MMIO instructions -> DOS2d -> compiled C -> POSIX store.
Explicit source-only fixture: neither this aperture nor RAM addresses are assigned.
"""
import argparse,hashlib,json,os,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,parse_image,FaultIO,BOOT,LEASE,BEGIN,CHUNK,STATUS,COMMIT,RELEASE,CODE,decode,md
from test_atlas_file_rpc_arm import Fixture
FIELDS='state armed fenced req id boot lease owner hrej hvalid hdata cwords hwords data result retires cmds writes fetches reads clocks'.split()
IDLE,FILL,QUEUED,CLAIMED,RESPONSE,READY,FENCED=range(7)
class Peer:
 def __init__(self,cmd):
  self.p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,text=True)
  self.ops=0
 def op(self,op,a=0,b=0,c=0):
  self.p.stdin.write(f'{op:x} {a:x} {b:x} {c:x}\n');self.p.stdin.flush()
  line=self.p.stdout.readline();assert line.startswith('R '),(line,self.p.stderr.read())
  r=dict(zip(FIELDS,map(lambda x:int(x,16),line.split()[1:]),strict=True));self.ops+=1
  if not r['hvalid']:assert r['hdata']==0
  return r
 def arm(self,boot,lease,owner=1,recovered=True):
  return self.op(0,boot,lease,owner|(int(recovered)<<16))
 def direct(self,offset,read=False,write=False,value=0,retire=True):
  return self.op(11,offset|(int(retire)<<3)|(int(read)<<4)|(int(write)<<5),value)
 def status(self):return self.direct(1,read=True)['data']
 def tag(self,r,wrong=0):return self.op(4,r['boot'],r['lease']+wrong,r['id'])
 def capture(self,r):
  self.tag(r);assert self.op(5,1)['state']==CLAIMED
  got=bytearray()
  for i in range(282):
   q=self.op(6);assert q['hvalid'] and q['hwords']==i+1 and not q['hrej']
   got+=struct.pack('<H',q['hdata'])
  assert self.op(6)['hrej'];return bytes(got)
 def publish(self,response):
  assert self.op(5,2)['state']==RESPONSE
  for i,w in enumerate(struct.unpack('<62H',response)):
   q=self.op(7,w);assert q['hwords']==i+1 and not q['hrej']
  assert self.op(5,3)['state']==READY
 def fill(self,packet):
  for i,w in enumerate(struct.unpack('<282H',packet)):self.op(2,i,w)
  self.op(3)
  q=self.op(1,20000,3);assert q['state']==QUEUED and q['req'] and q['result']==0,q
  return q
 def drain(self,expected=1):
  r=self.op(1,140000,2);assert r['result']==expected,r
  raw=struct.pack('<62H',*(self.op(10,4380+i)['data'] for i in range(62)))
  return r,raw
 def close(self):
  self.p.stdin.close();out=self.p.stdout.read();err=self.p.stderr.read();self.p.wait(20)
  assert self.p.returncode==0,(out,err)
def scenario(vvp,exe,rom,host,root):
 root.mkdir();io=FaultIO();store=GenerationStore.initialize(root/'store',build_image({'A.TXT':b'original'}),io=io);old=store.read()
 f=Fixture(host,store);assert f.bind()[0]==0
 a=Peer([*vvp,str(exe),f'+rom={rom}']);trace=hashlib.sha256();frames=0;ids=[];checks=0
 try:
  def ck(x):
   nonlocal checks
   checks+=1;assert x
  # Wrong or absent authority and non-retired/RMW/IRQ strobes don't reach RAM.
  ck(a.status()==0)
  ck(not a.arm(BOOT,LEASE,recovered=False)['armed'])
  ck(a.arm(BOOT,LEASE)['armed'])
  ck(a.status()==8)
  for flags in [5,3,7|8]: # service off, classic, IRQ active
   a.op(8,flags);ck(a.direct(0,write=True,value=1)['state']==IDLE);ck(a.status()==0)
  a.op(8,7)
  ck(a.direct(0,write=True,value=1,retire=False)['state']==IDLE)
  ck(a.direct(0,read=True,write=True,value=1)['state']==IDLE)
  ck(a.status()&32)
  a.direct(0,write=True,value=5);ck(a.status()==8)
  # Early SUBMIT and unread/overrun faults latch reject.
  ck(a.direct(0,write=True,value=1)['state']==FILL)
  ck(a.direct(2,write=True,value=0x5a5a)['cwords']==1)
  ck(a.direct(0,write=True,value=2)['state']==FILL)
  ck(not a.op(13)['req'] and a.status()&32)
  ck(a.direct(0,write=True,value=4)['state']==IDLE)
  a.direct(0,write=True,value=5);ck(a.status()==8)
  def exchange(packet,code='OK',outcome=None):
   nonlocal frames
   prev=a.op(10,11)
   q=a.fill(packet);ids.append(q['id'])
   ck(q['writes']-prev['writes']==282 and q['cmds']-prev['cmds']==2)
   a.tag(q,1);ck(a.op(5,1)['hrej'])
   captured=a.capture(q);ck(captured==packet)
   response=f.raw(captured,ingress=f.ingress(boot=q['boot'],lease=q['lease'],owner=q['owner']))
   a.publish(response)
   rr,raw=a.drain();ck(rr['state']==IDLE and rr['armed'] and raw==response)
   ck(rr['fetches']-prev['fetches']==62 and rr['reads']-prev['reads']==62 and rr['cmds']-prev['cmds']==3)
   trace.update(raw);frames+=1;v=decode(raw);ck(v['code']==code)
   if outcome:ck(v['outcome']==outcome)
   return v
  data=bytes(range(256))*2+b'xyz'
  t=exchange(f.wire(BEGIN,name=b'B.TXT',offset=len(data),payload=md(data)))['txid']
  for i in range(0,len(data),512):
   p=f.wire(CHUNK,txid=t,offset=i,payload=data[i:i+512]);r=exchange(p);ck(r['got']==min(i+512,len(data)))
  p=f.wire(COMMIT,txid=t);r=exchange(p,outcome='COMMITTED');ck(exchange(p,outcome='COMMITTED')==r and f.saves==1)
  exchange(f.wire(RELEASE,txid=t))
  ck(store.read_retained(old.receipt)==old)
  # A genuinely retired malformed/foreign echo never reaches a save.
  p=bytearray(f.wire(BEGIN,name=b'DENIED.TXT',offset=0,payload=md(b'')));p[-1]^=1
  exchange(bytes(p),'BAD_FRAME')
  from test_atlas_file_rpc import req
  exchange(req(BEGIN,boot=f.boot,epoch=f.epoch,owner=2,name=b'DENIED.TXT',offset=0,payload=md(b'')),'STALE_GRANT')
  ck(f.saves==1)
  # Guest timeout before CLAIM cancels without a backend invocation.
  q=a.fill(f.wire(BEGIN,name=b'TIMEOUT.TXT',offset=0,payload=md(b'')));ids.append(q['id'])
  rr,raw=a.drain(expected=2);ck(raw==bytes(124) and rr['state']==IDLE and rr['armed'] and f.saves==1)
  a.direct(0,write=True,value=5)
  # New independent lease and actual unknown-after-persist, no duplicate write.
  a.op(8,0);a.op(8,7);f.lease+=1;ck(f.bind()[0]==0);ck(a.arm(BOOT,f.lease)['armed'])
  t=exchange(f.wire(BEGIN,name=b'U.TXT',offset=1,payload=md(b'Z')))['txid']
  exchange(f.wire(CHUNK,txid=t,payload=b'Z'));io.fault='pointer-replaced'
  p=f.wire(COMMIT,txid=t);u=exchange(p,'IO','UNKNOWN');ck(exchange(p,'IO','UNKNOWN')==u and f.saves==2)
  exchange(f.wire(RELEASE,txid=t),'UNCERTAIN');io.fault=None
  r=f.reconcile();ck(decode(r)['outcome']=='PROPOSED_VISIBLE');trace.update(r)
  exchange(f.wire(RELEASE,txid=t))
  # Lost response after native submission: postclaim owner change irrevocably fences.
  a.op(8,0);a.op(8,7);f.lease+=1;ck(f.bind()[0]==0);ck(a.arm(BOOT,f.lease)['armed'])
  t=exchange(f.wire(BEGIN,name=b'C.TXT',offset=0,payload=md(b'')))['txid']
  p=f.wire(COMMIT,txid=t);q=a.fill(p);ids.append(q['id']);ck(a.capture(q)==p)
  response=f.raw(p);ck(decode(response)['outcome']=='COMMITTED' and f.saves==3);a.publish(response)
  ck(a.op(12,2)['fenced']);a.op(12,1)
  ck(a.status()==0 and a.direct(4,read=True)['data']==0)
  rr,raw=a.drain(expected=2);ck(raw==bytes(124) and rr['fenced'])
  ck(not a.arm(BOOT,f.lease)['armed'])
  ck(f.revoke()==0);f.lease+=1;ck(f.bind()[0]==0);ck(a.arm(BOOT,f.lease)['armed'])
  # Early ACK after all FETCH strobes, but last word not actually consumed.
  q=a.fill(f.wire(BEGIN,name=b'D.TXT',offset=0,payload=md(b'')));ids.append(q['id'])
  captured=a.capture(q);response=f.raw(captured);a.publish(response)
  ck(a.direct(4,read=True)['data']==0);ck(a.status()&32)
  for i,w in enumerate(struct.unpack('<62H',response)):
   q=a.direct(3,write=True,value=0);ck(q['cwords']==i+1);a.op(13)
   ck(a.status()&16)
   if i==0:ck(a.direct(3,write=True,value=0)['cwords']==1)
   if i==61:
    ck(a.direct(0,write=True,value=3)['state']==READY)
    ck(a.direct(4,read=True,retire=False)['data']==w and a.status()&16)
   ck(a.direct(4,read=True)['data']==w)
   ck(a.direct(4,read=True)['data']==0)
  ck(a.direct(0,write=True,value=3)['state']==IDLE)
  # No response survives loss of live owner in FILL or CPU reset.
  a.direct(0,write=True,value=5);ck(a.status()==8)
  ck(a.direct(0,write=True,value=1)['state']==FILL)
  ck(a.op(9)['state']==IDLE and not a.status())
  ck(not a.arm(BOOT,f.lease)['armed'])
  ck(store.read_retained(old.receipt)==old)
  ck({e.name:e.data for e in parse_image(store.read().image).entries}=={'A.TXT':b'original','B.TXT':data,'C.TXT':b'','U.TXT':b'Z'})
  ck(len(set(ids))==len(ids));last=a.op(10,11)
  return dict(checks=checks,pipe_operations=a.ops,native_frames=frames,retirements=last['retires'],cpu_clocks=last['clocks'],native_writes=last['writes'],native_fetches=last['fetches'],native_reads=last['reads'],native_commands=last['cmds'],wire_sha256=trace.hexdigest(),image_sha256=store.read().receipt.sha256,saves=f.saves,ids=ids)
 finally:a.close();f.finish()
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'rtl';host=d/'fixture';rom=d/'rom'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_guest_mmio','-o',str(exe),str(ROOT/'Hardware/hack_cpu.sv'),str(ROOT/'Hardware/atlas_file_transport.sv'),os.environ.get('ATLAS_GUEST_MMIO_SOURCE',str(ROOT/'Hardware/atlas_file_guest_mmio.sv')),str(ROOT/'Hardware/tb_atlas_file_guest_mmio.sv')],check=True)
  from hackasm import first_pass,second_pass
  lines=(ROOT/'Tools/atlas_file_guest_probe.asm').read_text().splitlines();binary=second_pass(lines,first_pass(lines))
  rom.write_text(''.join(f'{int(x,2):04x}\n' for x in binary)+'0000\n'*(32768-len(binary)))
  subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-pthread','-I'+str(ROOT/'Software/tools'),str(ROOT/'Tools/atlas_file_rpc_process_fixture.c'),str(ROOT/'Software/tools/atlas_file_rpc.c'),'-lcrypto','-o',str(host)],check=True)
  r=scenario([str(iv/'bin/vvp'),'-M',str(ivl)],exe,rom,[str(host)],d/'scenario');r['rom_words']=len(binary)
  print(json.dumps(r,indent=2))
  if a.report:a.report.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()

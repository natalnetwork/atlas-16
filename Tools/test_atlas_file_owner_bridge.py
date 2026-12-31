"""Actual DOS1f4b2c native grant -> trusted reference -> C and distinct CPU RTL peer.
The real ROM owner witness and the diagnostic CPU are separate simulated cores.
This fixture does not establish a deployable physical trust boundary.
"""
import argparse,dataclasses,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_file_guest_mmio import Peer,IDLE,READY,FENCED
from test_atlas_file_rpc import ROOT,GenerationStore,parse_image,BOOT,BEGIN,CHUNK,COMMIT,STATUS,RELEASE,CODE,decode,md
from test_atlas_file_rpc_arm import Fixture
def observation(receipt):
 r=dataclasses.asdict(receipt);r['generation']=str(r['generation']);return r
class Witness:
 def __init__(self,html,vectors,receipt):
  self.p=subprocess.Popen(['node',str(ROOT/'Software/simulator/test_dos2e_write_owner.cjs'),str(html),str(html),str(vectors),hex(BOOT),json.dumps(observation(receipt))],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,text=True)
  self.calls=0;self.ready=self.recv()
  assert self.ready['event']=='ready' and self.ready['sha']==receipt.sha256
 def recv(self):
  raw=self.p.stdout.readline();assert raw,(self.p.returncode,self.p.stderr.read())
  return json.loads(raw)
 def call(self,op,**kw):
  self.p.stdin.write(json.dumps(dict(op=op,**kw))+'\n');self.p.stdin.flush();self.calls+=1
  return self.recv()
 def close(self):
  self.p.stdin.write('{"op":"quit"}\n');self.p.stdin.flush()
  out,err=self.p.communicate(timeout=90);assert self.p.returncode==0,(out,err)
def scenario(vvp,exe,rom,host,root,html,vectors):
 sdk=(vectors/'SDK32.img').read_bytes();store=GenerationStore.initialize(root/'store',sdk);old=store.read()
 w=Witness(html,vectors,old.receipt);print("PASS actual native owner witness",w.ready,flush=True);a=Peer([*vvp,str(exe),f'+rom={rom}']);f=Fixture(host,store)
 trace=hashlib.sha256();frames=0;ids=[]
 try:
  r=w.call('prepare',observed=observation(old.receipt));print('PASS trusted prepare',flush=True);assert r['phase']=='PENDING';t=r['ticket']
  f.owner=t['owner'];f.lease=int(t['lease']);assert int(t['boot'])==BOOT and t['receipt']==observation(old.receipt)
  code,epoch=f.bind(old.receipt);print('PASS actual C bind',code,epoch,flush=True);assert code==0
  active=w.call('confirm',observed=observation(store.read().receipt),epoch=epoch)['live']
  assert active=={'boot':str(BOOT),'lease':str(f.lease),'owner':f.owner,'epoch':epoch}
  def poll():
   r=w.call('poll',observed=observation(store.read().receipt));assert r['live']==active and r['phase']=='ACTIVE'
  assert a.arm(BOOT,f.lease,f.owner)['armed']
  print('PASS confirmed owner-bound RTL arm',flush=True)
  def exchange(packet):
   nonlocal frames
   poll();q=a.fill(packet);ids.append(q['id'])
   assert (q['boot'],q['lease'],q['owner'])==(BOOT,f.lease,f.owner)
   captured=a.capture(q);assert captured==packet
   poll();response=f.raw(captured,ingress=f.ingress(boot=q['boot'],lease=q['lease'],owner=q['owner']));a.publish(response)
   poll();rr,raw=a.drain();assert rr['state']==IDLE and raw==response
   trace.update(raw);frames+=1;res=decode(raw);print('PASS native exchange',frames,res['code'],flush=True);assert res['code']=='OK';return res
  payload=b'Atlas16 native owner-bound write\x00\xff'
  t=exchange(f.wire(BEGIN,name=b'D2BOUND.TXT',offset=len(payload),payload=md(payload)))['txid']
  exchange(f.wire(CHUNK,txid=t,payload=payload));p=f.wire(COMMIT,txid=t)
  r=exchange(p);assert r['outcome']=='COMMITTED' and exchange(p)==r and f.saves==1
  assert store.read_retained(old.receipt).image==sdk
  assert {x.name:x.data for x in parse_image(store.read().image).entries}['D2BOUND.TXT']==payload
  # A terminal observation leaves the exact old generation pinned.
  poll();q=a.fill(f.wire(STATUS,txid=t));ids.append(q['id'])
  captured=a.capture(q);response=f.raw(captured);assert decode(response)['outcome']=='COMMITTED'
  a.publish(response);assert a.op(13)['state']==READY
  # Actual runtime media retirement permanently revokes the real native grant.
  x=w.call('retire');assert x['phase']=='REVOKE_REQUIRED' and x['live'] is None
  assert a.op(8,0)['state']==FENCED
  assert f.revoke()==0
  assert a.direct(4,read=True)['data']==0
  rr,raw=a.drain(expected=2);assert raw==bytes(124) and rr['fenced']
  r=w.call('finish');assert r['phase']=='IDLE'
  assert f.saves==1 and store.read_retained(old.receipt).image==sdk
  # Independent backend rejects the stale mount even for a fresh test-only
  # ingress; the owner adapter itself will not issue such a new grant.
  f.lease+=1;assert f.bind(old.receipt)[0]==CODE['STALE_GENERATION']
  return dict(owner_witness=w.ready,final_witness=r,trusted_commands=w.calls,native_frames=frames,native_frame_ids=ids,wire_sha256=trace.hexdigest(),
      prior_sha256=old.receipt.sha256,final_sha256=store.read().receipt.sha256,actual_saves=f.saves,actual_admits=f.admits,actual_inspects=f.inspects,
      diagnostic_cpu_retires=rr['retires'],diagnostic_word_writes=rr['writes'],diagnostic_word_reads=rr['reads'],diagnostic_clocks=rr['clocks'])
 finally:
  a.close();f.finish();w.close()
def main():
 p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('vectors',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'rtl';host=d/'fixture';rom=d/'rom'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_guest_mmio','-o',str(exe),str(ROOT/'Hardware/hack_cpu.sv'),str(ROOT/'Hardware/atlas_file_transport.sv'),str(ROOT/'Hardware/atlas_file_guest_mmio.sv'),str(ROOT/'Hardware/tb_atlas_file_guest_mmio.sv')],check=True)
  from hackasm import first_pass,second_pass
  lines=(ROOT/'Tools/atlas_file_guest_probe.asm').read_text().splitlines();binary=second_pass(lines,first_pass(lines))
  rom.write_text(''.join(f'{int(x,2):04x}\n' for x in binary)+'0000\n'*(32768-len(binary)))
  subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-pthread','-I'+str(ROOT/'Software/tools'),str(ROOT/'Tools/atlas_file_rpc_process_fixture.c'),str(ROOT/'Software/tools/atlas_file_rpc.c'),'-lcrypto','-o',str(host)],check=True)
  r=scenario([str(iv/'bin/vvp'),'-M',str(ivl)],exe,rom,[str(host)],d,a.html.resolve(),a.vectors.resolve())
  print(json.dumps(r,indent=2))
  if a.report:a.report.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()

"""Actual verified Hack CPU + captured RTL -> full native C store on x86/ARM.
Trusted owner/boot lease broker and preloaded AFW1 buffers are fixture
inputs; no production SYS/address allocation/physical Board claim.
"""
import argparse,hashlib,json,os,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_file_store_arm import Native
from test_atlas_file_guest_mmio import Peer,IDLE,FENCED
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,parse_image,md,decode,BEGIN,CHUNK,COMMIT,RELEASE,PHASE
from test_atlas_file_journal import OK,RESOLVED,PENDING,CLEAR,PROPOSED,FENCE
def scenario(vvp,exe,rom,cmd,root):
 root.mkdir();(root/'journal').mkdir(mode=0o700);store=GenerationStore.initialize(root/'store',build_image({'OLD.TXT':b'a'}));old=store.read()
 cpu=Peer([*vvp,str(exe),f'+rom={rom}']);host=Native(cmd,root,True);procs=[host];trace=hashlib.sha256();frames=0;ids=[]
 try:
  def arm(r,lease):
   host.bind(r,lease=lease);cpu.op(8,7)
   q=cpu.arm(host.boot,host.lease,host.owner);assert q['armed']
  def transfer(packet,*,corrupt=False):
   nonlocal frames
   q=cpu.fill(packet);ids.append(q['id'])
   assert (q['boot'],q['lease'],q['owner'])==(host.boot,host.lease,host.owner)
   capture=cpu.capture(q);assert capture==packet
   r=host.raw(capture,ingress=host.ingress(boot=q['boot'],lease=q['lease'],owner=q['owner']));trace.update(r);frames+=1
   sent=bytearray(r)
   if corrupt:sent[-1]^=1
   cpu.publish(bytes(sent));rr,raw=cpu.drain(expected=2 if corrupt else 1)
   if corrupt:assert rr['fenced'] and raw==bytes(124)
   else:assert rr['state']==IDLE and raw==r
   return decode(r)
  def fill(name,data):
   q=transfer(host.wire(BEGIN,name=name.encode(),offset=len(data),payload=md(data)));assert q['code']=='OK';t=q['txid']
   for i in range(0,len(data),512):
    q=transfer(host.wire(CHUNK,txid=t,offset=i,payload=data[i:i+512]));assert q['got']==min(i+512,len(data))
   return t
  def drain():
   q=cpu.op(8,0);assert not q['armed'] and not q['req']
   host.finish();assert host.state()['phase']==CLEAR
  arm(old.receipt,1)
  data=bytes(range(256))*2+b'xyz';t=fill('DATA.BIN',data);p=host.wire(COMMIT,txid=t)
  r=transfer(p);assert r['outcome']=='COMMITTED' and transfer(p)==r
  assert host.state()['phase']==RESOLVED
  transfer(host.wire(RELEASE,txid=t));host.finish(drained=False,expected=FENCE)
  assert host.state()['phase']==RESOLVED;drain()
  first=store.read();assert store.read_retained(old.receipt)==old
  # CRC-invalid actual persistent COMMITTED response. The actual native
  # CPU fails and fences rather than ACK; explicit recovery observes store.
  arm(first.receipt,2)
  t=fill('LOST.TXT',b'lost')
  r=transfer(host.wire(COMMIT,txid=t),corrupt=True);assert r['outcome']=='COMMITTED'
  after=store.read();assert host.state()['observed']==after.receipt
  assert host.recover()==(OK,PROPOSED,after.receipt)
  drain()
  # C process actually dies at pointer rename with durable proposal noted.
  # CPU in CLAIMED times out/fences, no host reply. New boot is recovered
  # explicitly; stale transport identity cannot be re-armed.
  arm(after.receipt,3)
  t=fill('REBOOT.TXT',b'boot');p=host.wire(COMMIT,txid=t)
  q=cpu.fill(p);ids.append(q['id']);assert cpu.capture(q)==p
  host.fault(crash=PHASE['pointer-replaced'])
  try:host.raw(p);raise AssertionError('missing cutover')
  except EOFError as e:assert e.args[0][0]==84,e
  rr,raw=cpu.drain(expected=2);assert rr['fenced'] and raw==bytes(124)
  assert not cpu.arm(q['boot'],q['lease'],q['owner'])['armed']
  actual=store.read();host=Native(cmd,root,False);procs.append(host);assert host.boot==q['boot']+1
  assert host.state()['phase']==PENDING;host.bind(actual.receipt,expected='UNCERTAIN')
  assert host.recover()==(OK,PROPOSED,actual.receipt);host.finish(startup=True);assert host.state()['phase']==CLEAR
  arm(actual.receipt,1)
  # A previous boot's request cannot be executed on a fresh actual trusted ingress.
  stale=transfer(p);assert stale['code']=='STALE_GRANT'
  t=fill('FINAL.TXT',b'final');r=transfer(host.wire(COMMIT,txid=t));assert r['outcome']=='COMMITTED';drain()
  final=store.read();assert {e.name:e.data for e in parse_image(final.image).entries}=={'OLD.TXT':b'a','DATA.BIN':data,'LOST.TXT':b'lost','REBOOT.TXT':b'boot','FINAL.TXT':b'final'}
  assert final.receipt.generation==4 and store.read_retained(old.receipt)==old
  last=cpu.op(10,11);host.stop()
  return dict(wire_frames=frames,wire_hash=trace.hexdigest(),final_image_hash=final.receipt.sha256,final_generation=final.receipt.generation,
      actual_cpu_retires=last['retires'],actual_total_sim_clocks=last['clocks'],native_puts=last['writes'],native_fetches=last['fetches'],native_reads=last['reads'],
      actual_transport_ids=ids,actual_cpu_crc_fence=1,actual_store_process_exit=1,recovery_verified=True,old_generation_retained=True)
 finally:
  cpu.close()
  for p in procs:p.abort()
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--cc',required=True);p.add_argument('--qemu-arm',required=True);p.add_argument('--sysroot',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';arm=a.sysroot.resolve();env=dict(os.environ,LD_LIBRARY_PATH=str(arm/'usr/lib/x86_64-linux-gnu')+':'+os.environ.get('LD_LIBRARY_PATH',''))
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=d/'rom';exe=d/'rtl';host=d/'host';target=d/'arm'
  from hackasm import first_pass,second_pass
  probe=(ROOT/'Tools/atlas_file_guest_probe.asm').read_text();fragment=(ROOT/'Tools/atlas_file_guest_receipt.asm').read_text()
  anchor='@3\nD=A\n@26304\nM=D\n@26305';assert probe.count(anchor)==1
  lines=probe.replace(anchor,fragment+'\n'+anchor).splitlines();binary=second_pass(lines,first_pass(lines))
  rom.write_text(''.join(f'{int(x,2):04x}\n' for x in binary)+'0000\n'*(32768-len(binary)))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_guest_mmio','-o',str(exe),*[str(ROOT/'Hardware'/n) for n in ('hack_cpu.sv','atlas_file_transport.sv','atlas_file_guest_mmio.sv','tb_atlas_file_guest_mmio.sv')]],check=True)
  flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-pthread','-I'+str(ROOT/'Software/tools')]
  armflags=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','-static','-D_FILE_OFFSET_BITS=64','-D_TIME_BITS=64','-I'+str(arm/'usr/include'),'-I'+str(arm/'usr/include/arm-linux-gnueabihf'),'-L'+str(arm/'usr/lib/arm-linux-gnueabihf')]
  files=[ROOT/'Tools/atlas_file_store_process_fixture.c',*[ROOT/'Software/tools'/n for n in ('atlas_file_store.c','atlas_file_durable.c','atlas_file_journal.c','atlas_file_rpc.c')]]
  subprocess.run(['cc',*flags,*map(str,files),'-lcrypto','-o',str(host)],check=True,env=env)
  subprocess.run([a.cc,*flags,*armflags,*map(str,files),'-lcrypto','-ldl','-lz','-lzstd','-o',str(target)],check=True,env=env)
  vvp=[str(iv/'bin/vvp'),'-M',str(ivl)]
  h=scenario(vvp,exe,rom,[str(host)],d/'host-store');print('PASS x86 actual CPU/RTL/native store',h['wire_frames'],flush=True)
  q=scenario(vvp,exe,rom,[a.qemu_arm,'-cpu','cortex-a9',str(target)],d/'arm-store');assert h==q,(h,q)
  result=dict(host=h,arm=q,exact=True,physical=False,diagnostic_rom_words=len(binary));print(json.dumps(result,indent=2))
  if a.report:a.report.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()

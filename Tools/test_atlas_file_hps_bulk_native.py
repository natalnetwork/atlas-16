"""Exact native ROM/real Hack CPU + retired bus + AFSB + C store.
The live-wait profile executes the CPU while the real bridge polls.
Host persistence wall time is not simulated; explicit delayed
publication separately exercises a real native cancel and recovery.
"""
import argparse,struct,hashlib,json,tempfile,subprocess
from pathlib import Path
from test_atlas_file_hps_bulk_link import BulkPeer,load_bulk,BASE,OK,WAIT,FAULT,NEEDS,RESOLVED,PROPOSED,CLEAR
from test_atlas_dos_write_gate import Linked
from test_atlas_file_rpc import ROOT,decode,BEGIN,CHUNK,COMMIT,RELEASE,md
from atlasfs import update_copy
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
class NativeBus:
 def __init__(self,link):self.link=link;self.counts=[0]*11;self.last=None;self.alter=None
 @property
 def ops(self):return self.link.ops
 def rd(self,reg):
  self.counts[1]+=1;self.last=self.link.op(29,reg,0,15);return self.last['data']
 def wr(self,reg,val):
  self.counts[0]+=1;self.last=self.link.op(28,reg,self.alter(reg,val) if self.alter else val,15)
 def op(self,k,a=0,b=0,c=0):
  if k==5:return self.link.op(30,a,b,c)
  if k==7:return self.link.op(33,a)
  raise AssertionError(k)
 def close(self):self.link.close()
class NativePeer(BulkPeer):
 def __init__(self,l,root,link,live,**store_options):super().__init__(l,root,NativeBus(link),**store_options);self.link_native=link;self.live_wait=live;self.capture_words=[];self.reply_words=[]
 def read(self,ctx,reg,out):
  r=super().read(ctx,reg,out)
  if r==0 and BASE<=reg<BASE+141:self.capture_words.append(out[0])
  return r
 def write(self,ctx,reg,value):
  r=super().write(ctx,reg,value)
  if r==0 and BASE<=reg<BASE+31:self.reply_words.append(value)
  return r
 def native_start(self):
  assert self.finish()==OK
  self.owner_result=self.link_native.owner(self.old,7)
  self.bind();self.link_native.ram(4095,0x1234);self.link_native.ram(4992,0xabcd);self.link_native.op(20)
 def exchange(self,op,**kw):
  a=self.link_native
  self.capture_words=[];self.reply_words=[]
  base=a.op(10,3617);q=a.fill_typed(self,op,**kw);assert q['req'] and q['result']==0
  before=tuple(self.bus.counts)
  a.op(31,int(self.live_wait));assert self.pump()==OK
  a.op(31,0);mid=a.op(10,3617)
  assert len(self.capture_words)==141 and struct.pack('<141I',*self.capture_words)==self.packet(op,**kw)
  assert len(self.reply_words)==31
  rr,reply=a.drain_linked();a.assert_clean();assert reply==struct.pack('<31I',*self.reply_words) and rr['state']==0
  assert self.pump()==WAIT
  self.frames+=1;self.hash.update(struct.pack('<141I',*self.capture_words)+reply)
  self.rows.append(dict(op=op,payload=len(kw.get('payload',b'')),build_retires=q['retires']-base['retires'],bridge_retires=mid['retires']-q['retires'],
                        total_retires=rr['retires']-base['retires'],bridge_clocks=mid['clocks']-q['clocks'],
                        sim_clocks=rr['clocks']-base['clocks'],hps_reads=self.bus.counts[1]-before[1],hps_writes=self.bus.counts[0]-before[0]))
  return decode(reply)
def compile_native(iv,exe,h):
 lib=iv/'lib/x86_64-linux-gnu/ivl'
 files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv',
  'atlas_file_transport.sv','atlas_file_guest_mmio.sv','atlas_ne2000_cdc_mailbox.sv','atlas_file_bulk_mover.sv',
  'atlas_file_hps_bulk_bridge.sv','atlas_file_hps_bulk_mmio.sv','experimental/atlas_reflected_file_crc.sv','tb_atlas_dos_write_gate.sv']
 subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_dos_write_gate',
  '-Ptb_atlas_dos_write_gate.CRC_PRESENT=1','-Ptb_atlas_dos_write_gate.BULK_PRESENT=1',
  f'-Ptb_atlas_dos_write_gate.H_HALF={h}','-o',str(exe),*[str(ROOT/'Hardware'/n) for n in files]],check=True)
 return [str(iv/'bin/vvp'),'-M',str(lib),str(exe)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--font',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--case');a=p.parse_args()
 iv=a.iverilog_root.resolve();raw,_,labels,_,_=build_rom(profile_source(a.font,True),profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True,file_gate_candidate=True,file_crc_candidate=True)
 assert hashlib.sha256(raw).hexdigest()=='c3915219108eee29bf831f2c77fd5f8112ba5251b6f1596c2419cb53eb38adad'
 out={}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=d/'rom';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  l=load_bulk(d/'lib.so')
  args=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',
    call='DOS2K_CALL',done='DOS2K_DONE',trap='DOS2K_TRAP',page='DOS2K_PAGE',ret='DOS2K_RETURN_WRITE',crc='DOS2K_REQUEST_CRC',
    txpc='DOS2K_TRANSPORT',replycrc='DOS2K_CRC_INIT',semantic='DOS2K_RESPONSE_SEMANTIC',
    soft_req='DOS2L_REQUEST_SOFT',soft_reply='DOS2L_REPLY_SOFT',hw_start='DOS2L_CRC_DRIVER',hw_end='DOS2L_CRC_END',irqpc='DOS2L_CRC_PUSHED')
  cases=[('paused',2,False),('live-normal-hps',2,True),('live-slow-hps',7,True),('delay-recover',2,True),('corrupt-reply',2,True)]
  for name,h,live in cases:
   if a.case and a.case!=name:continue
   cmd=compile_native(iv,d/('rtl-'+name),h)
   cmd+= [f'+rom={rom}']+[f'+{k.rstrip("_")}={labels[v][1]}' for k,v in args.items()]
   link=Linked(cmd);c=NativePeer(l,d/name,link,live)
   try:
    c.native_start()
    if name in ('delay-recover','corrupt-reply'):
     t=c.exchange(BEGIN,name=b'NEXT.TXT',offset=1,payload=md(b'x'))['txid'];assert t
     c.exchange(CHUNK,txid=t,payload=b'x')
     q=link.fill_typed(c,COMMIT,txid=t);assert q['req'];link.op(31,1)
     hit=[]
     def delayed(peer,k,reg,val):
      if not hit and k=='W' and reg==BASE:
       hit.append(True);link.op(32,65000)
     if name=='delay-recover':
      c.fault=delayed
      assert c.pump()==FAULT and hit==[True]
      c.fault=None
     else:
      def corrupt(reg,val):
       if reg==BASE+8 and not hit:hit.append(True);return val^1
       return val
      c.bus.alter=corrupt
      assert c.pump()==OK and hit==[True]
      c.bus.alter=None
     link.op(31,0)
     rr,reply=link.drain_linked(3);assert reply==bytes(124) and rr['fenced'];link.assert_clean()
     current=c.store.read();assert current.receipt.generation==1 and c.j.snapshot()['phase']==RESOLVED
     assert c.finish()==NEEDS and c.recover()==(OK,PROPOSED,current.receipt)
     assert c.finish()==OK and c.store.read()==current and c.store.read_retained(c.old.receipt)==c.old
     out[name]=dict(frames=c.frames,delay_clocks=65000 if name=="delay-recover" else 0,final_generation=current.receipt.generation,actual_retires=rr['retires'])
    else:
     data=bytes(range(256))*2+b'xyz';t=c.exchange(BEGIN,name=b'LINK.BIN',offset=len(data),payload=md(data))['txid'];assert t
     for pos in range(0,len(data),512):assert c.exchange(CHUNK,txid=t,offset=pos,payload=data[pos:pos+512])['got']==min(pos+512,len(data))
     r=c.exchange(COMMIT,txid=t);assert r['outcome']=='COMMITTED' and c.exchange(COMMIT,txid=t)==r
     assert c.exchange(RELEASE,txid=t)['code']=='OK'
     assert c.j.snapshot()['phase']==RESOLVED and c.finish()==OK and c.j.snapshot()['phase']==CLEAR
     assert c.store.read().image==update_copy(c.old.image,{'LINK.BIN':data}) and c.store.read_retained(c.old.receipt)==c.old
     assert c.hash.hexdigest()=='2ca51d3279dc231d65b8621c11fb5eb1874fd02833ba93121b04f3dfde022f5e'
     last=link.op(10,3617);assert link.op(23)['data']==1
     out[name]=dict(frames=c.frames,wire_sha=c.hash.hexdigest(),image_sha=c.store.read().receipt.sha256,actual_retires=last['retires'],actual_sim_clocks=last['clocks'],native_puts=last['writes'],native_fetches=last['fetches'],native_reads=last['reads'],
                    owner_publication_retires=c.owner_result['retires'],hardware_counts=link.hardware_counts(),rows=c.rows)
    print('PASS',name,out[name],flush=True)
   finally:c.close()
 if a.report:a.report.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()

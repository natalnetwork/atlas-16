"""Opt-in native protected pending/resume through actual AFSB and C store.
Fixture dispatches only the fixed common pending entry. Actual native
timer ISR advances time; no wall-clock/physical scheduler claim.
"""
import argparse,hashlib,struct,json,tempfile,subprocess,os,sys,importlib.util
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_write_gate import Linked
from test_atlas_file_hps_bulk_native import NativePeer,BASE
from test_atlas_file_hps_bulk_link import load_bulk,OK,WAIT,FAULT,NEEDS,RESOLVED,PROPOSED,CLEAR
from test_atlas_file_rpc import ROOT,decode,BEGIN,CHUNK,COMMIT,RELEASE,md
from atlasfs import update_copy
class AsyncPeer(NativePeer):
 def start_pending(self,op,**kw):
  a=self.link_native;self.capture_words=[];self.reply_words=[]
  base=a.op(10,3617);q=a.fill_typed(self,op,**kw);assert q['req'] and q['result']==0
  r=a.op(1,1000000,2);assert r['result']==4 and r['data']!=0xdead
  assert a.read(3526)==6 and a.read(3525)==12 and a.read(3616)==1
  assert r['writes']==q['writes'] and r['cmds']==q['cmds']
  return base,q,r
 def resume_pending(self):
  a=self.link_native;a.op(35);r=a.op(1,1000000,2)
  assert r['result']==4 and r['data']!=0xdead
  return r
 def finish_native(self,expected=1):
  a=self.link_native;a.op(35);rr,reply=a.drain_linked(expected);a.assert_clean()
  return rr,reply
 def exchange(self,op,**kw):
  a=self.link_native;base,q,pending=self.start_pending(op,**kw)
  assert self.pump()==OK
  assert len(self.capture_words)==141 and struct.pack('<141I',*self.capture_words)==self.packet(op,**kw)
  rr,reply=self.finish_native()
  assert reply==struct.pack('<31I',*self.reply_words) and rr['state']==0 and self.pump()==WAIT
  self.frames+=1;self.hash.update(struct.pack('<141I',*self.capture_words)+reply)
  self.rows.append(dict(op=op,payload=len(kw.get('payload',b'')),build_retires=q['retires']-base['retires'],
                        pending_retires=pending['retires']-q['retires'],total_retires=rr['retires']-base['retires'],sim_clocks=rr['clocks']-base['clocks']))
  return decode(reply)
def compile_native(iv,exe):
 lib=iv/'lib/x86_64-linux-gnu/ivl'
 files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv',
  'atlas_file_transport.sv','atlas_file_guest_mmio.sv','atlas_ne2000_cdc_mailbox.sv','atlas_file_bulk_mover.sv',
  'atlas_file_hps_bulk_bridge.sv','atlas_file_hps_bulk_mmio.sv','experimental/atlas_reflected_file_crc.sv','tb_atlas_dos_write_gate.sv']
 subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_dos_write_gate',
  '-Ptb_atlas_dos_write_gate.CRC_PRESENT=1','-Ptb_atlas_dos_write_gate.BULK_PRESENT=1','-Ptb_atlas_dos_write_gate.ASYNC_PRESENT=1',
  '-o',str(exe),*[str(ROOT/'Hardware'/n) for n in files]],check=True)
 return [str(iv/'bin/vvp'),'-M',str(lib),str(exe)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--font',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--case');a=p.parse_args()
 if os.environ.get('ATLAS_ASYNC_SOURCE'):
  spec=importlib.util.spec_from_file_location('atlas_dos_async_wait',os.environ['ATLAS_ASYNC_SOURCE'])
  m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 opts=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True,file_gate_candidate=True,file_crc_candidate=True)
 source=profile_source(a.font,True);base,*_=build_rom(source,**opts);assert hashlib.sha256(base).hexdigest()=='c3915219108eee29bf831f2c77fd5f8112ba5251b6f1596c2419cb53eb38adad'
 raw,_,labels,budget,_=build_rom(source,**opts,file_async_candidate=True)
 assert budget['common_linked_words']<=24576
 out={}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=d/'rom';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  l=load_bulk(d/'lib.so')
  args=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',
    call='DOS2K_CALL',done='DOS2K_DONE',trap='DOS2K_TRAP',page='DOS2K_PAGE',ret='DOS2K_RETURN_WRITE',crc='DOS2K_REQUEST_CRC',
    txpc='DOS2K_TRANSPORT',replycrc='DOS2K_CRC_INIT',semantic='DOS2K_RESPONSE_SEMANTIC',
    soft_req='DOS2L_REQUEST_SOFT',soft_reply='DOS2L_REPLY_SOFT',hw_start='DOS2L_CRC_DRIVER',hw_end='DOS2L_CRC_END',irqpc='DOS2L_CRC_PUSHED',
    pending='DOS2O_PENDING',resume='DOS2O_RESUME',pendwrite='DOS2O_PENDING_WRITE')
  cmd=compile_native(a.iverilog_root.resolve(),d/'rtl')+[f'+rom={rom}']+[f'+{k.rstrip("_")}={labels[v][1]}' for k,v in args.items()]
  for name in ('normal','long-wrap','expiry','backwards','high-jump','negative-budget','timer-loss','wrong-marker','wrong-selector','wrong-owner','disabled-timer'):
   if a.case and a.case!=name:continue
   link=Linked(cmd);c=AsyncPeer(l,d/name,link,False)
   try:
    c.native_start()
    if name=='normal':
     data=bytes(range(256))*2+b'xyz';t=c.exchange(BEGIN,name=b'LINK.BIN',offset=len(data),payload=md(data))['txid'];assert t
     for pos in range(0,len(data),512):assert c.exchange(CHUNK,txid=t,offset=pos,payload=data[pos:pos+512])['got']==min(pos+512,len(data))
     r=c.exchange(COMMIT,txid=t);assert r['outcome']=='COMMITTED' and c.exchange(COMMIT,txid=t)==r
     assert c.exchange(RELEASE,txid=t)['code']=='OK'
     assert c.finish()==OK and c.j.snapshot()['phase']==CLEAR
     assert c.store.read().image==update_copy(c.old.image,{'LINK.BIN':data})
     assert c.hash.hexdigest()=='2ca51d3279dc231d65b8621c11fb5eb1874fd02833ba93121b04f3dfde022f5e'
     out[name]=dict(frames=c.frames,wire_sha=c.hash.hexdigest(),image_sha=c.store.read().receipt.sha256,rows=c.rows)
    elif name in ('long-wrap','expiry','backwards','high-jump','negative-budget','timer-loss'):
     t=c.exchange(BEGIN,name=b'NEXT.TXT',offset=1,payload=md(b'x'))['txid'];assert t
     c.exchange(CHUNK,txid=t,payload=b'x')
     if name=='long-wrap':link.op(36,65534,65535)
     elif name in ('backwards','high-jump'):link.op(36,100,2)
     base,q,pending=c.start_pending(COMMIT,txid=t)
     before=(link.read(21),link.read(22));hit=[];res=[]
     def delayed(peer,k,reg,val):
      if hit or k!='W' or reg!=BASE:return
      hit.append(True)
      if name=='long-wrap':
       link.op(34,1500)
       r=c.resume_pending();assert r['writes']==q['writes'] and r['cmds']==q['cmds']
      else:
       if name=='expiry':link.op(34,5000)
       elif name=='backwards':link.op(37,2,99)
       elif name=='high-jump':link.op(37,3,3)
       elif name=='negative-budget':link.op(37,6,0x8000)
       elif name=='timer-loss':link.op(37,4,0)
       rr,reply=c.finish_native(3);assert reply==bytes(124) and rr['fenced'];res.append(rr)
     c.fault=delayed
     if name=='long-wrap':
      assert c.pump()==OK and hit==[True]
      c.fault=None;rr,reply=c.finish_native();assert decode(reply)['outcome']=='COMMITTED' and reply==struct.pack('<31I',*c.reply_words)
      assert struct.pack('<141I',*c.capture_words)==c.packet(COMMIT,txid=t)
      after=(link.read(21),link.read(22));assert ((after[1]<<16|after[0])-(before[1]<<16|before[0]))&0xffffffff==1500
      assert c.finish()==OK and c.j.snapshot()['phase']==CLEAR
      out[name]=dict(before=before,after=after,delay_ticks=1500,result=rr['result'],retires=rr['retires']-base['retires'],final_generation=c.store.read().receipt.generation)
     else:
      assert c.pump()==FAULT and hit==[True] and res
      c.fault=None;rr=res[0];current=c.store.read();assert current.receipt.generation==1
      assert c.j.snapshot()['phase']==RESOLVED and c.finish()==NEEDS
      assert c.recover()==(OK,PROPOSED,current.receipt) and c.finish()==OK
      out[name]=dict(before=before,after=(link.read(21),link.read(22)),delay_ticks=5000 if name=='expiry' else 0,result=rr['result'],final_generation=current.receipt.generation,retires=rr['retires']-base['retires'])
    elif name=='disabled-timer':
     link.op(38,0);base=link.op(10,3617);rr=link.fill_typed(c,BEGIN,name=b'NO.TXT',payload=md(b''));assert rr['result']==2 and rr['writes']==base['writes'] and rr['cmds']==base['cmds']
     link.assert_clean();assert c.finish()==OK and c.store.read()==c.old
     out[name]=dict(result=rr['result'],writes=0,final_generation=0)
    else:
     base,q,pending=c.start_pending(BEGIN,name=b'NO.TXT',payload=md(b''))
     link.op(37,*{'wrong-marker':(0,0),'wrong-selector':(1,2),'wrong-owner':(5,8)}[name])
     link.op(35);rr=link.op(1,1000000,2)
     assert rr['data']==0xdead and rr['writes']==q['writes'] and rr['cmds']==q['cmds']
     assert c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
     assert c.finish()==OK
     out[name]=dict(trap=True,writes=rr['writes']-q['writes'],final_generation=0)
    assert c.store.read_retained(c.old.receipt)==c.old
    print('PASS',name,out[name],flush=True)
   finally:c.close()
 if a.report:a.report.write_text(json.dumps(dict(rom_sha=hashlib.sha256(raw).hexdigest(),budget=budget,cases=out),indent=2)+'\n')
if __name__=='__main__':main()

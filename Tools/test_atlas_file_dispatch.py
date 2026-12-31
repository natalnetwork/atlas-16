"""Private actual AtlasOS render-boundary dispatch, real IRQ/timer, idle hold.
No PC injection for resume/return; initial render-complete proof and typed
request remain trusted test inputs. Not a public SYS or physical release.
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

class DispatchPeer(NativePeer):
 def counts(self):
  return {name:self.link_native.op(42,i)['data'] for i,name in enumerate(('sleep','watchdog','irq_wakes','other_wakes','returns','irqs','pc'))}
 def start_pending(self,op,**kw):
  a=self.link_native;self.capture_words=[];self.reply_words=[]
  base=a.op(10,3617);a.prepare(self,op,**kw);q=a.op(40,1000000,1)
  assert q['req'] and q['result']==0,('actual render boundary must submit',q)
  r=a.op(40,1000000,2);assert r['result']==4 and r['data']!=0xdead,r
  assert a.read(3526)==6 and a.read(3525)==12 and a.read(3616)==1
  assert r['writes']==q['writes'] and r['cmds']==q['cmds']
  return base,q,r
 def finish_native(self,expected=1,clocks=1000000):
  a=self.link_native
  r=a.op(40,clocks,0);assert r['result']==expected and r['data']!=0xdead,r
  raw=struct.pack('<62H',*(a.read(4380+i) for i in range(62)))
  a.assert_clean();return r,raw
 def exchange(self,op,**kw):
  a=self.link_native;counts=self.counts();base,q,pending=self.start_pending(op,**kw)
  # CPU runs during bridge work, hardware idles at the fixed pending PC.
  a.op(31,1);assert self.pump()==OK;a.op(31,0)
  assert len(self.capture_words)==141 and struct.pack('<141I',*self.capture_words)==self.packet(op,**kw)
  rr,reply=self.finish_native()
  assert reply==struct.pack('<31I',*self.reply_words) and rr['state']==0 and self.pump()==WAIT
  after=self.counts();assert after['returns']==counts['returns']+1
  self.frames+=1;self.hash.update(struct.pack('<141I',*self.capture_words)+reply)
  self.rows.append(dict(op=op,payload=len(kw.get('payload',b'')),build_retires=q['retires']-base['retires'],
                        pending_retires=pending['retires']-q['retires'],total_retires=rr['retires']-base['retires'],sim_clocks=rr['clocks']-base['clocks'],
                        sleep_clocks=after['sleep']-counts['sleep'],timer_irqs=after['irqs']-counts['irqs']))
  return decode(reply)
def compile_native(iv,exe):
 lib=iv/'lib/x86_64-linux-gnu/ivl'
 files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv',
  'atlas_file_transport.sv','atlas_file_guest_mmio.sv','atlas_ne2000_cdc_mailbox.sv','atlas_file_bulk_mover.sv',
  'atlas_file_hps_bulk_bridge.sv','atlas_file_hps_bulk_mmio.sv','atlas_file_wait_gate.sv','timer.sv','atlas_irq_controller.sv',
  'experimental/atlas_reflected_file_crc.sv','tb_atlas_dos_write_gate.sv']
 subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_dos_write_gate',
  '-Ptb_atlas_dos_write_gate.CRC_PRESENT=1','-Ptb_atlas_dos_write_gate.BULK_PRESENT=1','-Ptb_atlas_dos_write_gate.ASYNC_PRESENT=1','-Ptb_atlas_dos_write_gate.DISPATCH_PRESENT=1',
  '-o',str(exe),*[str(ROOT/'Hardware'/n) for n in files]],check=True)
 return [str(iv/'bin/vvp'),'-M',str(lib),str(exe)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--font',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--case');p.add_argument('--baseline',action='store_true');p.add_argument('--loader-banked',action='store_true');p.add_argument('--app-stage',action='store_true');p.add_argument('--dos-scene',action='store_true');p.add_argument('--app-begin',action='store_true');p.add_argument('--app-dispatch',action='store_true');a=p.parse_args();assert not (a.baseline and (a.loader_banked or a.app_stage or a.dos_scene or a.app_begin or a.app_dispatch))
 if os.environ.get('ATLAS_DISPATCH_SOURCE'):
  spec=importlib.util.spec_from_file_location('atlas_dos_file_dispatch',os.environ['ATLAS_DISPATCH_SOURCE'])
  m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 opts=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True,file_gate_candidate=True,file_crc_candidate=True,file_async_candidate=True)
 source=profile_source(a.font,True);base,*_=build_rom(source,**opts);assert hashlib.sha256(base).hexdigest()=='4af06c652bdabb372946a4a555b18fbe2c3002f7e4ae3023ebe2ebd0002c25d3'
 raw,_,labels,budget,_=build_rom(source,**opts,**({} if a.baseline else {'file_dispatch_candidate':True,'file_loader_banked_candidate':a.loader_banked or a.app_stage or a.dos_scene or a.app_begin or a.app_dispatch,'file_app_stage_candidate':a.app_stage or a.dos_scene or a.app_begin or a.app_dispatch,'file_scene_banked_candidate':a.dos_scene or a.app_begin or a.app_dispatch,'file_app_begin_candidate':a.app_begin or a.app_dispatch,'file_app_dispatch_candidate':a.app_dispatch}))
 assert budget['common_linked_words']<=24576
 out={}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=d/'rom';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  l=load_bulk(d/'lib.so')
  args=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',kernel='KERNEL_START',kernel_return='CONSOLE_STEP',
    call='SHELL_APP_RENDER_OK',done='DOS2K_DONE',trap='DOS2K_TRAP',page='DOS2K_PAGE',ret='DOS2K_RETURN_WRITE',crc='DOS2K_REQUEST_CRC',
    txpc='DOS2K_TRANSPORT',replycrc='DOS2K_CRC_INIT',semantic='DOS2K_RESPONSE_SEMANTIC',
    soft_req='DOS2L_REQUEST_SOFT',soft_reply='DOS2L_REPLY_SOFT',hw_start='DOS2L_CRC_DRIVER',hw_end='DOS2L_CRC_END',irqpc='DOS2L_CRC_PUSHED',
    pending='DOS2O_PENDING',resume='DOS2O_RESUME',pendwrite='DOS2O_PENDING_WRITE')
  cmd=compile_native(a.iverilog_root.resolve(),d/'rtl')+[f'+rom={rom}']+[f'+{k.rstrip("_")}={labels[v][1]}' for k,v in args.items()]
  for name in ('normal','no-arm','invalid-arm','no-lease','disabled-before','disabled-after','real-clock-delay','deadline','watchdog','watchdog-after-tick','ready-after-three','wrong-marker','wrong-selector','wrong-owner'):
   if a.case and a.case!=name:continue
   link=Linked(cmd);c=DispatchPeer(l,d/name,link,True)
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
     assert c.counts()['returns']==6 and c.counts()['sleep']>0
     out[name]=dict(frames=c.frames,wire_sha=c.hash.hexdigest(),image_sha=c.store.read().receipt.sha256,rows=c.rows,counters=c.counts())
    elif name in ('no-arm','invalid-arm','no-lease'):
     before=link.op(10,3617);link.ram(3616,0 if name=='no-arm' else 2)
     if name=='no-lease':link.op(43,3254,0)
     link.op(3)
     rr=link.op(40,10000,0)
     assert rr['writes']==before['writes'] and rr['cmds']==before['cmds'] and rr['result']==0
     assert (rr['data']==0xdead)==(name=='invalid-arm'),rr
     assert c.counts()['returns']==int(name!='invalid-arm')
     assert c.finish()==OK and c.store.read()==c.old
     out[name]=dict(retire_delta=rr['retires']-before['retires'],trap=name=='invalid-arm',counters=c.counts())
    elif name=='disabled-before':
     link.op(38,0);base=link.op(10,3617);link.prepare(c,BEGIN,name=b'NO.TXT',payload=md(b''))
     rr,reply=c.finish_native(2)
     assert rr['writes']==base['writes'] and rr['cmds']==base['cmds'] and reply==bytes(124)
     assert c.finish()==OK and c.store.read()==c.old
     out[name]=dict(result=rr['result'],writes=0,counts=c.counts())
    elif name in ('real-clock-delay','deadline','watchdog','watchdog-after-tick','ready-after-three','disabled-after'):
     t=c.exchange(BEGIN,name=b'NEXT.TXT',offset=1,payload=md(b'x'))['txid'];assert t
     c.exchange(CHUNK,txid=t,payload=b'x')
     if name=='real-clock-delay':link.op(36,65534,65535)
     if name=='deadline':link.op(36,60000,3)
     base,q,pending=c.start_pending(COMMIT,txid=t)
     before=c.counts();start=(link.read(21),link.read(22));start_stamp=(link.read(4510),link.read(4511));hit=[];res=[];mid=[]
     def delayed(peer,k,reg,val):
      if hit or k!='W' or reg!=BASE:return
      hit.append(True)
      if name=='real-clock-delay':
       before_wait=link.op(10,3617);before_idle=c.counts()
       r=link.op(40,200000,0);assert r['result']==4 and r['writes']==q['writes'] and r['cmds']==q['cmds'],r
       after_idle=c.counts();duration=r['clocks']-before_wait['clocks'];idle=after_idle['sleep']-before_idle['sleep']
       assert duration==200000 and idle>190000
       mid.append(dict(clocks=duration,retire_delta=r['retires']-before_wait['retires'],sleep_clocks=idle,counts=after_idle))
      elif name=='deadline':
       rr=link.op(41,5000);assert rr['result']==3 and rr['fenced'],rr
       reply=struct.pack('<62H',*(link.read(4380+i) for i in range(62)))
       assert reply==bytes(124);link.assert_clean();res.append(rr)
      elif name=='disabled-after':
       link.op(37,8,1)
       rr,reply=c.finish_native(3,100000);assert reply==bytes(124) and rr['fenced'];res.append(rr)
      else:
       if name=='watchdog-after-tick':
        link.op(40,100000,0);link.op(40,10000,2)
        assert c.counts()['irqs']-before['irqs']>=1
       link.op(37,7,1)
       if name=='ready-after-three':
        # Leave exactly three bounded wakeups without a tick, then
        # allow the host response. Same-tick READY remains valid.
        link.op(40,198000,0);r=link.op(40,10000,2)
        assert r['result']==4 and c.counts()['watchdog']-before['watchdog']==3,(r,c.counts(),before)
       else:
        rr,reply=c.finish_native(3,500000);assert reply==bytes(124) and rr['fenced'];res.append(rr)
     c.fault=delayed
     if name in ('real-clock-delay','ready-after-three'):
      assert c.pump()==OK and hit==[True]
      c.fault=None;rr,reply=c.finish_native();after=c.counts()
      assert decode(reply)['outcome']=='COMMITTED' and c.finish()==OK
      elapsed=(link.read(21),link.read(22))
      if name=='real-clock-delay':
       assert after['irqs']-before['irqs']>=3 and after['sleep']-before['sleep']>190000, (before,after)
       assert ((elapsed[1]<<16|elapsed[0])-(start[1]<<16|start[0]))&0xffffffff>=3
      else:assert after['watchdog']-before['watchdog']==3 and after['irqs']==before['irqs']
      out[name]=dict(before=start,after=elapsed,retire_delta=rr['retires']-base['retires'],counts_before=before,counts_after=after,delay_mid=mid)
     else:
      assert c.pump()==FAULT and hit==[True] and res
      c.fault=None;current=c.store.read();after=c.counts()
      if name in ('watchdog','watchdog-after-tick'):assert after['watchdog']-before['watchdog']==4,(before,after)
      elif name=='disabled-after':assert after['watchdog']==before['watchdog'] and after['other_wakes']-before['other_wakes']==1
      else:
       now=(link.read(21),link.read(22))
       assert ((now[1]<<16|now[0])-(start_stamp[1]<<16|start_stamp[0]))&0xffffffff>=5000
       assert after['irqs']-before['irqs']>4900,(before,after)
       mid.append(dict(start=start_stamp,now=now,irq_delta=after['irqs']-before['irqs']))
      assert current.receipt.generation==1 and c.j.snapshot()['phase']==RESOLVED and c.finish()==NEEDS
      assert c.recover()==(OK,PROPOSED,current.receipt) and c.finish()==OK
      out[name]=dict(result=res[0]['result'],final_generation=current.receipt.generation,counts_before=before,counts_after=after,deadline=mid)
    else:
     _,q,_=c.start_pending(BEGIN,name=b'NO.TXT',payload=md(b''))
     link.op(37,*{'wrong-marker':(0,0),'wrong-selector':(1,2),'wrong-owner':(5,8)}[name])
     rr=link.op(40,10000,0)
     assert rr['data']==0xdead and rr['writes']==q['writes'] and rr['cmds']==q['cmds'],rr
     assert c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR and c.finish()==OK
     out[name]=dict(trap=True,writes=0,counts=c.counts())
    assert c.store.read_retained(c.old.receipt)==c.old
    print('PASS',name,out[name],flush=True)
   finally:c.close()
 if a.report:a.report.write_text(json.dumps(dict(rom_sha=hashlib.sha256(raw).hexdigest(),budget=budget,cases=out),indent=2)+'\n')
if __name__=='__main__':main()

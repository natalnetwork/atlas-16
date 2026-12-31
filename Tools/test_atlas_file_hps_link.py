"""C supervisor + relative register adapter + real two-clock RTL + C store."""
import argparse,ctypes as C,json,os,struct,subprocess,tempfile,hashlib,sys,shlex
from pathlib import Path
from test_atlas_file_hps_bridge import Bus,HERE,ROOT,CAP,IDLE,FILL,QUEUED,READY,FENCED
sys.path.insert(0,str(ROOT/'Tools'));sys.path.insert(0,str(ROOT/'Software/tools'))
from test_atlas_file_supervisor import Transport,Status,LIVE,OK,WAIT,DENIED,FAULT,NEEDS,RESTART
from test_atlas_file_durable import Backend
from test_atlas_file_store import Store
from test_atlas_file_journal import J,NEW,CLEAR,RESOLVED,PROPOSED
from test_atlas_file_rpc import Ingress,Rcp,rcp,pyr,req,md,decode,BEGIN,CHUNK,COMMIT,RELEASE,GenerationStore,build_image,parse_image
from atlasfs import update_copy
READ32=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint,C.POINTER(C.c_uint32))
WRITE32=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint,C.c_uint32)
class IO(C.Structure):
 _fields_=[('context',C.c_void_p),('read32',READ32),('write32',WRITE32),('live',LIVE)]
def load(out,extra_sources=()):
 p=ROOT/'Software/tools'
 # Build against the exact tracked DOS2m sources plus the new adapter.
 subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-pthread',*shlex.split(os.environ.get('ATLAS_HPS_CFLAGS','')),'-I'+str(p),'-I'+str(HERE),
    *[str(p/x) for x in ('atlas_file_journal.c','atlas_file_rpc.c','atlas_file_durable.c','atlas_file_store.c')],os.environ.get('ATLAS_HPS_SUP_SOURCE',str(p/'atlas_file_supervisor.c')),
    os.environ.get('ATLAS_HPS_LINK_SOURCE',str(ROOT/'Software/tools/atlas_file_hps_link.c')),*map(str,extra_sources),'-lcrypto','-o',str(out)],check=True)
 from test_atlas_file_store import load as oldload
 l=oldload(out);v=C.c_void_p
 l.atlas_file_hps_link_create.argtypes=[C.POINTER(IO),C.c_uint];l.atlas_file_hps_link_create.restype=v
 l.atlas_file_hps_link_destroy.argtypes=[v];l.atlas_file_hps_link_destroy.restype=None
 l.atlas_file_hps_link_transport.argtypes=[v,C.POINTER(Transport)];l.atlas_file_hps_link_transport.restype=C.c_int
 l.atlas_sup_create.argtypes=[v,C.POINTER(Backend),C.POINTER(Transport),C.c_uint32];l.atlas_sup_create.restype=v
 l.atlas_sup_destroy.argtypes=[v];l.atlas_sup_destroy.restype=None
 l.atlas_sup_bind.argtypes=[v,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint16)]
 l.atlas_sup_pump.argtypes=[v,C.c_uint64];l.atlas_sup_finish.argtypes=[v]
 l.atlas_sup_recover.argtypes=[v,C.POINTER(C.c_uint8),C.POINTER(Rcp)]
 for x in ('bind','pump','finish','recover'):getattr(l,'atlas_sup_'+x).restype=C.c_int
 return l
class Peer:
 def __init__(self,l,root,bus):
  self.l=l;self.bus=bus;self.errors=[];self.fault=None;self.last_action=0;self.identity=None;self.witness=None;self.enabled=True
  self.rd=READ32(self.read);self.wr=WRITE32(self.write);self.lv=LIVE(self.live);self.io=IO(None,self.rd,self.wr,self.lv)
  root.mkdir();(root/'journal').mkdir(mode=0o700);self.j=J(l,root/'journal',NEW);assert self.j.code==0
  self.store=GenerationStore.initialize(root/'store',build_image({'OLD.TXT':b'a'}));self.old=self.store.read();self.b=Store(l,root/'store');assert self.b.code==0
  self.link=l.atlas_file_hps_link_create(C.byref(self.io),300);assert self.link
  self.transport=Transport();assert not l.atlas_file_hps_link_transport(self.link,C.byref(self.transport))
  self.s=l.atlas_sup_create(self.j.h,C.byref(self.b.backend),C.byref(self.transport),10000);assert self.s
  self.boot=self.j.snapshot()['boot'];self.epoch=0;self.t=0;self.frames=0;self.hash=hashlib.sha256();self.rows=[]
 def read(self,_,reg,out):
  try:
   z=self.bus.rd(reg)
   if self.fault:
    r=self.fault(self,'R',reg,z)
    if isinstance(r,tuple):z=r[0]
    elif r is not None:return r
   out[0]=z;return 0
  except Exception as e:self.errors.append(e);return -1
 def write(self,_,reg,value):
  try:
   self.bus.wr(reg,value)
   if reg==8:self.last_action=value&7
   if self.fault:
    r=self.fault(self,'W',reg,value)
    if r is not None:return r
   return 0
  except Exception as e:self.errors.append(e);return -1
 def live(self,_,g,r):return int(self.enabled and self.identity==(g.contents.boot,g.contents.lease,g.contents.owner) and self.witness==pyr(r.contents))
 def finish(self):return self.l.atlas_sup_finish(self.s)
 def bind(self,lease=1):
  self.identity=(self.boot,lease,7);self.witness=self.store.read().receipt
  self.bus.op(5,self.boot,lease,7|0x10000)
  e=C.c_uint32();why=C.c_uint16();g=Ingress(*self.identity)
  r=self.l.atlas_sup_bind(self.s,C.byref(g),C.byref(rcp(self.witness)),self.t,C.byref(e),C.byref(why));assert r==OK,(r,why.value)
  self.epoch=e.value
 def pump(self):
  self.t+=1;return self.l.atlas_sup_pump(self.s,self.t)
 def packet(self,op,**kw):return req(op,**({'boot':self.boot,'epoch':self.epoch,'owner':7}|kw))
 def fill(self,raw):
  assert self.bus.op(2,1)['phase']==FILL
  for i,w in enumerate(struct.unpack('<282H',raw)):assert self.bus.op(3,w)['cwords']==i+1
  assert self.bus.op(2,2)['phase']==QUEUED
 def exchange(self,op,**kw):
  raw=self.packet(op,**kw);self.fill(raw)
  start=self.bus.last['time'];reads,writes=self.bus.counts[1],self.bus.counts[0]
  assert self.pump()==OK
  self.rows.append(dict(op=op,payload=len(kw.get('payload',b'')),hps_reads=self.bus.counts[1]-reads,hps_writes=self.bus.counts[0]-writes,sim_ns=self.bus.last['time']-start))
  assert self.pump()==WAIT
  words=[]
  for i in range(62):
   q=self.bus.op(4);assert q['cvalid'] and q['cwords']==i+1
   words.append(q['word'])
  assert self.bus.op(2,3)['phase']==IDLE
  reply=struct.pack('<62H',*words);self.frames+=1;self.hash.update(raw+reply)
  return decode(reply)
 def recover(self):
  k=C.c_uint8();r=Rcp();x=self.l.atlas_sup_recover(self.s,C.byref(k),C.byref(r))
  return x,k.value,pyr(r) if r.sectors else None
 def close(self):
  self.l.atlas_sup_destroy(self.s);self.l.atlas_file_hps_link_destroy(self.link);self.b.close();self.j.close()
  assert not self.errors,self.errors
  self.bus.close()
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--ratio',nargs=2,type=int);p.add_argument('--case');args=p.parse_args()
 iv=args.iverilog_root.resolve();v=iv/'lib/x86_64-linux-gnu/ivl';out={}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);l=load(d/'lib.so');exe=d/'rtl'
  for h,c in ([tuple(args.ratio)] if args.ratio else [(3,5),(7,2),(2,9)]):
   subprocess.run([str(iv/'bin/iverilog'),'-B',str(v),'-g2012','-s','tb_file_hps_bridge',f'-Ptb_file_hps_bridge.H_HALF={h}',f'-Ptb_file_hps_bridge.C_HALF={c}','-o',str(exe),str(ROOT/'Hardware/atlas_ne2000_cdc_mailbox.sv'),str(ROOT/'Hardware/atlas_file_transport.sv'),str(ROOT/'Hardware/atlas_file_hps_bridge.sv'),str(ROOT/'Hardware/tb_file_hps_bridge.sv')],check=True)
   if not args.case or args.case=='normal':
    bus=Bus([str(iv/'bin/vvp'),'-M',str(v),str(exe)]);bus.op(9,8);a=Peer(l,d/f'p{h}_{c}',bus)
    try:
     assert a.finish()==OK;a.bind()
     data=bytes(range(256))*2+b'xyz';t=a.exchange(BEGIN,name=b'LINK.BIN',offset=len(data),payload=md(data))['txid'];assert t
     for pos in range(0,len(data),512):assert a.exchange(CHUNK,txid=t,offset=pos,payload=data[pos:pos+512])['got']==min(pos+512,len(data))
     q=a.exchange(COMMIT,txid=t);assert q['outcome']=='COMMITTED' and a.exchange(COMMIT,txid=t)==q
     assert a.exchange(RELEASE,txid=t)['code']=='OK'
     assert a.finish()==OK and a.j.snapshot()['phase']==CLEAR
     assert a.store.read().image==update_copy(a.old.image,{'LINK.BIN':data})
     assert a.store.read_retained(a.old.receipt)==a.old
     assert a.hash.hexdigest()=='2ca51d3279dc231d65b8621c11fb5eb1874fd02833ba93121b04f3dfde022f5e'
     assert a.store.read().receipt.sha256=='0583b7d1b0dc388249e5870e51d03492ee59f3e23db85866170fc14464752aac'
     out[f'{h}:{c}']=dict(ops=bus.ops,frames=a.frames,wire_sha=a.hash.hexdigest(),image_sha=a.store.read().receipt.sha256,rows=a.rows)
     print('PASS',h,c,out[f'{h}:{c}'],flush=True)
    finally:a.close()
   # Actual storage result may have changed before a bus response is
   # lost. The adapter must independently stop and recover, not retry.
   for mode in ('lost_publish_go','lost_read_word','access_loss_publish','changed_snapshot_word','wrong_snapshot_seq'):
    if args.case and args.case!=mode:continue
    bus=Bus([str(iv/'bin/vvp'),'-M',str(v),str(exe)]);bus.op(9,8);a=Peer(l,d/f'p{h}_{c}_{mode}',bus)
    try:
     assert a.finish()==OK;a.bind()
     t=a.exchange(BEGIN,name=b'NEXT.TXT',offset=1,payload=md(b'x'))['txid'];assert t
     assert a.exchange(CHUNK,txid=t,payload=b'x')['got']==1
     a.fill(a.packet(COMMIT,txid=t));hit=[];seen=[]
     def fail(peer,k,reg,val):
      if mode=='changed_snapshot_word' and k=='R' and reg==26 and peer.last_action==3 and len(seen)<2:
       seen.append(val)
       if len(seen)==2:hit.append(True);return (val^0x10000,)
      if mode=='wrong_snapshot_seq' and k=='R' and reg==20 and peer.last_action==3 and len(seen)<2:
       seen.append(val)
       if len(seen)==2:hit.append(True)
       return (val+1,)
      if hit:return None
      if mode=='lost_read_word' and k=='R' and reg==26 and peer.last_action==3:
       hit.append(True);return -1
      if mode in ('lost_publish_go','access_loss_publish') and k=='W' and reg==16 and peer.last_action==6:
       hit.append(True)
       if mode=='access_loss_publish':peer.bus.op(7,0)
       return -1
     a.fault=fail
     assert a.pump()==FAULT and hit==[True]
     a.fault=None
     if mode=='access_loss_publish':
      # No HPS access means no actual drain proof or evidence release.
      assert a.finish()==FAULT and a.j.snapshot()['phase']==RESOLVED
      bus.op(7,1)
     current=a.store.read()
     assert not bus.op(4)['cvalid'] # stop/revoke, no stale guest result
     if mode in ('lost_read_word','changed_snapshot_word','wrong_snapshot_seq'):
      assert current==a.old and a.j.snapshot()['phase']==CLEAR
      assert a.finish()==OK
     else:
      assert current.receipt.generation==1 and a.j.snapshot()['phase']==RESOLVED
      assert a.finish()==NEEDS
      assert a.recover()==(OK,PROPOSED,current.receipt)
      assert a.finish()==OK and a.store.read()==current
     assert a.j.snapshot()['phase']==CLEAR and a.store.read_retained(a.old.receipt)==a.old
     out[f'{h}:{c}:{mode}']=dict(ops=bus.ops,frames=a.frames,final_generation=current.receipt.generation)
     print('PASS',h,c,mode,out[f'{h}:{c}:{mode}'],flush=True)
    finally:a.close()
 if args.report:args.report.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()

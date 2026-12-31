"""C bulk supervisor, actual AFSB relative bus/CDC and durable C store."""
import argparse,ctypes as C,json,struct,tempfile,hashlib
from pathlib import Path
from test_atlas_file_hps_bulk_bridge import BulkBus,compile_sim,BASE,IDLE
from test_atlas_file_hps_link import (Peer,load,IO,READ32,WRITE32,Transport,Status,LIVE,
 Backend,Store,J,NEW,CLEAR,RESOLVED,PROPOSED,Ingress,Rcp,rcp,pyr,req,md,decode,BEGIN,CHUNK,COMMIT,RELEASE,
 GenerationStore,build_image,update_copy,OK,WAIT,FAULT,NEEDS)
CAPTURE=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(Ingress),C.c_uint32,C.POINTER(C.c_uint8),C.POINTER(Status))
PUBLISH=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(Ingress),C.c_uint32,C.POINTER(C.c_uint8),C.POINTER(Status))
class Bulk(C.Structure):
 _fields_=[('context',C.c_void_p),('capture',CAPTURE),('publish',PUBLISH)]
def load_bulk(out,extra_sources=()):
 l=load(out,extra_sources);v=C.c_void_p
 l.atlas_file_hps_link_bulk_transport.argtypes=[v,C.POINTER(Transport),C.POINTER(Bulk)];l.atlas_file_hps_link_bulk_transport.restype=C.c_int
 l.atlas_sup_create_bulk.argtypes=[v,C.POINTER(Backend),C.POINTER(Transport),C.POINTER(Bulk),C.c_uint32];l.atlas_sup_create_bulk.restype=v
 return l
class BulkPeer(Peer):
 def __init__(self,l,root,bus,**store_options):
  self.l=l;self.bus=bus;self.errors=[];self.fault=None;self.last_action=0;self.identity=None;self.witness=None;self.enabled=True
  self.rd=READ32(self.read);self.wr=WRITE32(self.write);self.lv=LIVE(self.live);self.io=IO(None,self.rd,self.wr,self.lv)
  root.mkdir();(root/'journal').mkdir(mode=0o700);self.j=J(l,root/'journal',NEW);assert self.j.code==0
  self.store=GenerationStore.initialize(root/'store',build_image({'OLD.TXT':b'a'}));self.old=self.store.read();self.b=Store(l,root/'store',**store_options);assert self.b.code==0
  self.link=l.atlas_file_hps_link_create(C.byref(self.io),10000);assert self.link
  self.transport=Transport();self.bulk=Bulk();assert not l.atlas_file_hps_link_bulk_transport(self.link,C.byref(self.transport),C.byref(self.bulk))
  self.s=l.atlas_sup_create_bulk(self.j.h,C.byref(self.b.backend),C.byref(self.transport),C.byref(self.bulk),10000);assert self.s
  self.boot=self.j.snapshot()['boot'];self.epoch=0;self.t=0;self.frames=0;self.hash=hashlib.sha256();self.rows=[]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--ratio',nargs=2,type=int);p.add_argument('--case');args=p.parse_args()
 out={}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);l=load_bulk(d/'lib.so');exe=d/'rtl'
  for h,c in ([tuple(args.ratio)] if args.ratio else [(3,5),(7,2),(2,9)]):
   cmd=compile_sim(args.iverilog_root.resolve(),exe,h,c)
   if not args.case or args.case=='normal':
    bus=BulkBus(cmd);bus.op(9,8);a=BulkPeer(l,d/f'p{h}_{c}',bus)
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
   for mode in ('lost_publish_go','lost_capture_word','lost_response_word','access_loss_publish','changed_snapshot_word','wrong_snapshot_seq','corrupt_capture','bad_capture_counter','bad_response_counter'):
    if args.case and args.case!=mode:continue
    bus=BulkBus(cmd);bus.op(9,8);a=BulkPeer(l,d/f'p{h}_{c}_{mode}',bus)
    try:
     assert a.finish()==OK;a.bind()
     t=a.exchange(BEGIN,name=b'NEXT.TXT',offset=1,payload=md(b'x'))['txid'];assert t
     assert a.exchange(CHUNK,txid=t,payload=b'x')['got']==1
     a.fill(a.packet(COMMIT,txid=t));hit=[];seen=[]
     def fail(peer,k,reg,val):
      if mode=='changed_snapshot_word' and k=='R' and reg==26 and peer.last_action==2 and len(seen)<2:
       seen.append(val)
       if len(seen)==2:hit.append(True);return (val^0x10000,)
      if mode=='wrong_snapshot_seq' and k=='R' and reg==20 and peer.last_action==2 and len(seen)<2:
       seen.append(val)
       if len(seen)==2:hit.append(True)
       return (val+1,)
      if hit:return None
      if mode=='bad_capture_counter' and k=='R' and reg==28 and val==141:
       hit.append(True);return (140,)
      if mode=='bad_response_counter' and k=='R' and reg==29 and val==31:
       hit.append(True);return (30,)
      if mode in ('lost_capture_word','corrupt_capture') and k=='R' and reg==BASE+16:
       hit.append(True)
       if mode=='corrupt_capture':return (val^1,)
       return -1
      if mode=='lost_response_word' and k=='W' and reg==BASE+7:
       hit.append(True);return -1
      if mode in ('lost_publish_go','access_loss_publish') and k=='W' and reg==16 and peer.last_action==6:
       hit.append(True)
       if mode=='access_loss_publish':peer.bus.op(7,0)
       return -1
     a.fault=fail
     if mode=='corrupt_capture':
      # File RPC validates CRC independently: no commit, but valid
      # device-level error reply is returned; transport itself can finish.
      assert a.pump()==OK and hit==[True]
      reply=struct.pack('<62H',*(bus.op(4)['word'] for _ in range(62)))
      assert bus.op(2,3)['phase']==IDLE
      assert decode(reply)['code']=='BAD_FRAME' and a.store.read()==a.old
      a.fault=None;assert a.finish()==OK
     else:
      assert a.pump()==FAULT and hit==[True];a.fault=None
      if mode=='access_loss_publish':
       assert a.finish()==FAULT and a.j.snapshot()['phase']==RESOLVED
       bus.op(7,1)
      current=a.store.read()
      assert not bus.op(4)['cvalid']
      if mode in ('lost_capture_word','changed_snapshot_word','wrong_snapshot_seq','bad_capture_counter'):
       assert current==a.old and a.j.snapshot()['phase']==CLEAR
       assert a.finish()==OK
      else:
       assert current.receipt.generation==1 and a.j.snapshot()['phase']==RESOLVED
       assert a.finish()==NEEDS
       assert a.recover()==(OK,PROPOSED,current.receipt)
       assert a.finish()==OK and a.store.read()==current
     assert a.j.snapshot()['phase']==CLEAR and a.store.read_retained(a.old.receipt)==a.old
     out[f'{h}:{c}:{mode}']=dict(ops=bus.ops,frames=a.frames,final_generation=a.store.read().receipt.generation)
     print('PASS',h,c,mode,out[f'{h}:{c}:{mode}'],flush=True)
    finally:a.close()
 if args.report:args.report.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()

"""Actual two-clock packed-frame bridge and file transport; no target MMIO."""
import argparse,subprocess,tempfile,struct,hashlib,json,os
from pathlib import Path
from test_atlas_file_hps_bridge import ROOT,Bus,SNAP,ARM,CLAIM,PUBLISH,IDLE,FILL,QUEUED,CLAIMED,READY,FENCED,CLR
CAP=0x41465342 # AFSB
BASE=32
class BulkBus(Bus):
 def poll(self,fn):
  for _ in range(10000):
   q=self.rd(1)
   if fn(q):return q
  raise AssertionError(("bulk timeout",q))
def compile_sim(iv,exe,h,c):
 v=iv/'lib/x86_64-linux-gnu/ivl'
 subprocess.run([str(iv/'bin/iverilog'),'-B',str(v),'-g2012','-s','tb_file_hps_bulk_bridge',
  f'-Ptb_file_hps_bulk_bridge.H_HALF={h}',f'-Ptb_file_hps_bulk_bridge.C_HALF={c}','-o',str(exe),
  str(ROOT/'Hardware/atlas_ne2000_cdc_mailbox.sv'),str(ROOT/'Hardware/atlas_file_transport.sv'),
  os.environ.get('ATLAS_MOVER_SOURCE',str(ROOT/'Hardware/atlas_file_bulk_mover.sv')),
  os.environ.get('ATLAS_BULK_SOURCE',str(ROOT/'Hardware/atlas_file_hps_bulk_bridge.sv')),
  str(ROOT/'Hardware/tb_file_hps_bulk_bridge.sv')],check=True)
 return [str(iv/'bin/vvp'),'-M',str(v),str(exe)]
def make_frame(a,raw):
 assert a.op(2,1)['phase']==FILL
 for i,w in enumerate(struct.unpack('<282H',raw)):assert a.op(3,w)['cwords']==i+1
 q=a.op(2,2);assert q['req'] and q['phase']==QUEUED;return q['id']
def run(a):
 b,l,o=0x1234567887654321,0x76543210fedcba98,7
 tag=(b,l,o)
 a.op(9,8);assert a.rd(0)==CAP;a.stopped()
 q=a.call(SNAP);assert q['quiet'] and q['phase']==IDLE and not q['armed']
 def arm(lease):
  tag=(b,lease,o);a.op(5,b,lease,o|0x10000);a.unstop();q=a.call(ARM,tag);assert q['armed'];return tag
 def stop():
  a.wr(18,1)
  # drain any outstanding accepted-edge command, but never replay GO
  for _ in range(500):
   q=a.rd(1)
   if q&4:a.wr(17,a.rd(20))
   elif q&0x70==0x70 and not q&0x104:break
  else:raise AssertionError(('drain',q))
  a.wr(19,CLR);q=a.call(SNAP);assert q['quiet'] and not q['armed']
 raw=bytes((i*73+19)&255 for i in range(564));rsp=bytes((i*19+5)&255 for i in range(124))
 tag=arm(l);rid=make_frame(a,raw)
 seq=a.launch(CLAIM,tag,rid);q=a.reply(seq,ack=False)
 assert (q['phase'],q['cwords'],q['hwords'],q['rejected'])==(CLAIMED,282,282,0)
 # Before the precise ACK, no payload is disclosed. Wrong ACK latches
 # a fault and cannot make a captured frame readable.
 assert a.rd(BASE)==0 and a.rd(1)&8
 a.wr(17,seq+1);assert a.rd(1)&4 and a.rd(BASE)==0
 stop()
 tag=arm(l+1);rid=make_frame(a,raw)
 q=a.call(CLAIM,tag,rid);assert q['phase']==CLAIMED and q['hwords']==282 and not q['rejected']
 got=struct.pack('<141I',*(a.rd(BASE+i) for i in range(141)));assert got==raw
 assert a.rd(28)==141
 for i,w in enumerate(struct.unpack('<31I',rsp)):a.wr(BASE+i,w)
 assert a.rd(29)==31
 seq=a.launch(PUBLISH,tag,rid)
 words=[]
 for _ in range(1000):
  q=a.op(4)
  if q['cvalid']:break
 assert q['cvalid'] and q['cwords']==1;words.append(q['word'])
 for i in range(1,62):
  q=a.op(4);assert q['cvalid'] and q['cwords']==i+1;words.append(q['word'])
 assert a.op(2,3)['phase']==IDLE
 q=a.reply(seq);assert q['phase']==READY and q['cwords']==0 and q['hwords']==62 and not q['rejected']
 actual=struct.pack('<62H',*words);assert actual==rsp
 assert a.call(SNAP)['phase']==IDLE
 # A second frame in the same lease must be entirely overwritten.
 raw2=bytes(x^255 for x in raw);rid=make_frame(a,raw2)
 assert a.call(CLAIM,tag,rid)['hwords']==282
 assert struct.pack('<141I',*(a.rd(BASE+i) for i in range(141)))==raw2
 for i,w in enumerate(struct.unpack('<31I',rsp)):a.wr(BASE+i,w)
 assert a.call(PUBLISH,tag,rid)['phase']==READY
 assert struct.pack('<62H',*(a.op(4)['word'] for _ in range(62)))==rsp
 assert a.op(2,3)['phase']==IDLE;stop()
 # Wrong sequential index, incomplete read, partial stage and early
 # publish cannot act. STOP masks old memory and requires new lease.
 tag=arm(l+2);rid=make_frame(a,raw)
 assert a.call(CLAIM,tag,rid)['phase']==CLAIMED
 assert a.rd(BASE+1)==0 and a.rd(1)&8;stop();assert a.rd(BASE)==0;stop()
 tag=arm(l+3);rid=make_frame(a,raw);assert a.call(CLAIM,tag,rid)['phase']==CLAIMED
 assert a.rd(BASE)==struct.unpack_from('<I',raw)[0]
 a.wr(BASE,0x1234);assert a.rd(1)&8;stop()
 tag=arm(l+4);rid=make_frame(a,raw)
 assert a.call(CLAIM,tag,rid)['phase']==CLAIMED
 for i in range(141):a.rd(BASE+i)
 a.wr(BASE,0xfeedface);a.stage(a.rd(2),PUBLISH,tag,rid);a.wr(16,0x474f2121)
 assert a.rd(1)&8 and a.op(10)['phase']==CLAIMED;stop()
 # Full response with mismatched frame token is refused at GO.
 tag=arm(l+5);rid=make_frame(a,raw);assert a.call(CLAIM,tag,rid)['phase']==CLAIMED
 for i in range(141):a.rd(BASE+i)
 for i,w in enumerate(struct.unpack('<31I',rsp)):a.wr(BASE+i,w)
 a.stage(a.rd(2),PUBLISH,tag,rid+1);a.wr(16,0x474f2121)
 assert a.rd(1)&8 and a.op(10)['phase']==CLAIMED;stop()
 # Wrong witness capture cannot disclose a frame.
 tag=arm(l+6);rid=make_frame(a,raw);seq=a.launch(CLAIM,(b,l+99,o),rid)
 assert a.reply(seq,ack=False)['rejected'];stop()
 # Genuine guest cancellation while mover is active.
 tag=arm(l+7);rid=make_frame(a,raw);seq=a.launch(CLAIM,tag,rid);a.op(2,4)
 assert a.reply(seq,ack=False)['rejected'];stop()
 # CPU-domain owner loss after a capture prevents further payload reads.
 tag=arm(l+8);rid=make_frame(a,raw);assert a.call(CLAIM,tag,rid)['phase']==CLAIMED
 assert a.rd(BASE)==struct.unpack_from('<I',raw)[0]
 a.op(6,0);a.op(9,8);assert a.rd(BASE+1)==0 and a.rd(1)&8;stop()
 # Actual access loss during capture and stale stage after reset.
 tag=arm(l+9);rid=make_frame(a,raw);seq=a.launch(CLAIM,tag,rid);a.op(7,0);a.op(9,60)
 assert a.rd(BASE)==0 and not a.rd(1)&4
 a.op(7,1);stop();assert a.rd(BASE)==0;stop()
 tag=arm(l+10);rid=make_frame(a,raw);a.launch(CLAIM,tag,rid);a.op(8);a.op(9,8);a.stopped()
 assert a.rd(2)==1 and a.rd(BASE)==0;stop()
 a.op(5,b,l+10,o);a.unstop();assert a.call(ARM,(b,l+10,o))['rejected'];stop()
 return dict(ops=a.ops,reads=a.counts[1],writes=a.counts[0],request_sha=hashlib.sha256(raw).hexdigest(),
             reply_sha=hashlib.sha256(actual).hexdigest())
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--ratio',type=int,nargs=2);args=p.parse_args()
 out={}
 with tempfile.TemporaryDirectory() as td:
  exe=Path(td)/'sim'
  for h,c in ([tuple(args.ratio)] if args.ratio else [(3,5),(7,2),(2,9)]):
   a=BulkBus(compile_sim(args.iverilog_root.resolve(),exe,h,c))
   try:out[f'{h}:{c}']=run(a);print('PASS',h,c,out[f'{h}:{c}'],flush=True)
   finally:a.close()
 if args.report:args.report.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()

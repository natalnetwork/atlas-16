"""Real two-clock relative register bridge fixture, no physical mapping."""
import argparse,subprocess,tempfile,struct,hashlib,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HERE=Path(__file__).resolve().parent
CAP=0x4146534d;GO=0x474f2121;CLR=0x434c5221
SNAP,ARM,CLAIM,READ,RBEGIN,WRITE,PUBLISH,REVOKE=range(8)
IDLE,FILL,QUEUED,CLAIMED,RESPONSE,READY,FENCED=range(7)
FIELDS='data phase armed fenced req id boot lease owner cwords cvalid word time'.split()
class Bus:
 def __init__(self,cmd):
  self.p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=0);self.ops=0;self.counts=[0]*11;self.last=None
 def op(self,k,a=0,b=0,c=0):
  self.p.stdin.write(f'{k:x} {a:x} {b:x} {c:x}\n');self.p.stdin.flush();s=self.p.stdout.readline()
  assert s.startswith('R '),(k,s,self.p.poll());self.ops+=1;self.counts[k]+=1
  self.last=dict(zip(FIELDS,map(lambda x:int(x,16),s.split()[1:]),strict=True));return self.last
 def wr(self,a,b,be=15):return self.op(0,a,b,be)
 def rd(self,a,be=15):return self.op(1,a,0,be)['data']
 def poll(self,fn):
  for _ in range(500):
   q=self.rd(1)
   if fn(q):return q
  raise AssertionError(('timeout',q))
 def stopped(self):return self.poll(lambda q:q&0x70==0x70 and not q&0x104)
 def unstop(self):
  self.wr(18,0);self.poll(lambda q:not q&0x30 and q&2)
 def stage(self,seq,op,tag=(0,0,0),id=0,word=0):
  b,l,o=tag
  for i,w in enumerate((op|(word<<16),b&0xffffffff,b>>32,l&0xffffffff,l>>32,o,id,seq)):self.wr(8+i,w)
 def launch(self,op,tag=(0,0,0),id=0,word=0):
  self.poll(lambda q:q&2);seq=self.rd(2);assert seq
  self.stage(seq,op,tag,id,word);assert self.rd(3)==255
  self.wr(16,GO);return seq
 def reply(self,seq,ack=True):
  self.poll(lambda q:q&4)
  def get():return [self.rd(x) for x in range(20,28)]
  v=get();assert v==get() and v[0]==seq
  b=v[1]|v[2]<<32;l=v[3]|v[4]<<32;o=v[6]&65535;w=v[6]>>16;z=v[7]
  assert not z>>26
  r=dict(seq=seq,boot=b,lease=l,owner=o,id=v[5],word=w,phase=z&7,armed=(z>>3)&1,req=(z>>4)&1,
         read_valid=(z>>5)&1,rejected=(z>>6)&1,quiet=(z>>7)&1,cwords=(z>>8)&511,hwords=(z>>17)&511)
  if ack:self.wr(17,seq);self.poll(lambda q:q&2)
  return r
 def call(self,op,tag=(0,0,0),id=0,word=0):return self.reply(self.launch(op,tag,id,word))
 def close(self):
  self.p.stdin.close();err=self.p.stderr.read();self.p.wait(20);assert self.p.returncode==0,err
def run(a):
 tag=(0x1234567887654321,0x76543210fedcba98,7);b,l,o=tag
 a.op(9,8);assert a.rd(0)==CAP;a.stopped()
 q=a.call(SNAP);assert q['quiet'] and q['phase']==IDLE and not q['armed']
 # independent owner proof, stopped transport still denies arm.
 assert a.op(5,b,l,o|0x10000)['armed']==0
 assert a.call(ARM,tag)['rejected']
 a.unstop();assert a.call(ARM,(b,l+1,o))['rejected']
 q=a.call(ARM,tag);assert q['armed'] and q['id']==0 and q['phase']==IDLE
 # actual guest fills 282 words and submits.
 assert a.op(2,1)['phase']==FILL
 raw=bytes((i*73+19)&255 for i in range(564))
 for i,w in enumerate(struct.unpack('<282H',raw)):assert a.op(3,w)['cwords']==i+1
 q=a.op(2,2);rid=q['id'];assert rid and q['req'] and q['phase']==QUEUED
 assert a.call(CLAIM,(b,l+1,o),rid)['rejected']
 q=a.call(CLAIM,tag,rid);assert q['phase']==CLAIMED and not q['rejected']
 assert a.call(RBEGIN,tag,rid)['rejected']
 got=[]
 for i in range(282):
  q=a.call(READ,tag,rid);assert q['phase']==CLAIMED and q['read_valid'] and not q['rejected'] and q['hwords']==i+1
  got.append(q['word'])
 assert struct.pack('<282H',*got)==raw
 assert a.call(READ,tag,rid)['rejected']
 assert a.call(RBEGIN,tag,rid)['phase']==RESPONSE
 response=bytes((i*19+5)&255 for i in range(124))
 for i,w in enumerate(struct.unpack('<62H',response)):
  q=a.call(WRITE,tag,rid,word=w);assert q['hwords']==i+1 and not q['rejected']
 seq=a.launch(PUBLISH,tag,rid)
 # Guest may consume entire result before HPS acknowledges its own
 # response. Accepted-edge snapshot must remain the original READY.
 words=[]
 # Guest starts reading immediately as PUBLISH crosses into CPU.
 # In an earlier state a read is rejected without advancing.
 for _ in range(500):
  q=a.op(4)
  if q['cvalid']:break
 assert q['cvalid'] and q['cwords']==1
 words.append(q['word'])
 for i in range(1,62):
  q=a.op(4);assert q['cvalid'] and q['cwords']==i+1
  words.append(q['word'])
 assert a.op(2,3)['phase']==IDLE
 a.poll(lambda q:q&4);a.wr(17,seq+1);assert a.rd(1)&8 and a.rd(1)&4
 # A bad ACK cannot consume the existing immutable status. The exact
 # ACK may drain it, but a sticky fault prevents further commands.
 q=a.reply(seq,ack=False);assert q['phase']==READY and q['cwords']==0 and q['hwords']==62
 a.wr(17,seq);a.wr(18,1);a.stopped();a.wr(19,CLR);a.unstop()
 # Fresh independent lease after stop; no use of old one.
 tag=(b,l+1,o);a.op(5,*tag[:2],o|0x10000);assert a.call(ARM,tag)['armed']
 assert struct.pack('<62H',*words)==response
 assert a.call(SNAP)['phase']==IDLE
 # Stop is independent of command channel, cannot claim quiescence
 # until old CDC result is acknowledged and both domains drain.
 q=a.op(2,1);assert q['phase']==FILL
 a.op(3,0x4321);seq=a.launch(SNAP);a.wr(18,1)
 a.poll(lambda q:q&4)
 assert not a.rd(1)&64
 a.reply(seq);a.stopped();q=a.call(SNAP);assert q['quiet'] and not q['armed']
 # Partial stage and bad command sequence cannot execute. Clear only
 # at a proven stopped transaction boundary.
 a.wr(8,0);a.wr(16,GO);assert a.rd(1)&8
 a.wr(19,CLR);assert not a.rd(1)&8 and a.rd(3)==0
 seq=a.rd(2);a.stage(seq+1,SNAP);a.wr(16,GO);assert a.rd(1)&8
 a.wr(19,CLR);assert a.rd(2)==seq
 assert a.rd(0,be=3)==0;a.wr(8,0,be=3);assert a.rd(1)&8;a.wr(19,CLR)
 # Access loss while response in flight must wipe visibility and
 # hold stop until explicit clearance; no stale response on reconnect.
 seq=a.launch(SNAP);a.op(7,0);a.op(9,60);assert a.rd(1)&4==0
 a.op(7,1);a.stopped();assert not a.rd(1)&4;a.wr(19,CLR)
 assert a.call(SNAP)['quiet']
 # Fresh independent lease and revoke on actual owner loss.
 tag=(b,l+2,o);a.op(5,*tag[:2],o|0x10000);a.unstop()
 assert a.call(ARM,tag)['armed'];a.op(6,0)
 q=a.call(SNAP);assert not q['armed']
 a.wr(18,1);a.stopped();assert a.call(SNAP)['quiet']
 # Coordinated reset with an outstanding partial request. New hardware
 # sequence alone is not recovery and cannot authenticate old owner.
 fresh=(b,l+3,o);a.op(5,*fresh[:2],o|0x10000);a.unstop()
 assert a.call(ARM,fresh)['armed'];assert a.op(2,1)['phase']==FILL
 a.op(3,0xabcd);a.op(8);a.op(9,8);a.stopped()
 assert a.rd(2)==1 and a.call(SNAP)['quiet']
 a.op(5,*fresh[:2],o);a.unstop();assert a.call(ARM,fresh)['rejected']
 fresh2=(b+1,l+4,o);a.op(5,*fresh2[:2],o|0x10000);assert a.call(ARM,fresh2)['armed']
 a.wr(18,1);a.stopped();assert a.call(SNAP)['quiet']
 return dict(ops=a.ops,reads=a.counts[1],writes=a.counts[0],request_sha=hashlib.sha256(raw).hexdigest(),reply_sha=hashlib.sha256(response).hexdigest())
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--ratio',nargs=2,type=int);args=p.parse_args()
 iv=args.iverilog_root.resolve();v=iv/'lib/x86_64-linux-gnu/ivl';out={}
 with tempfile.TemporaryDirectory() as td:
  exe=Path(td)/'sim'
  for h,c in ([tuple(args.ratio)] if args.ratio else [(3,5),(7,2),(2,9)]):
   subprocess.run([str(iv/'bin/iverilog'),'-B',str(v),'-g2012','-s','tb_file_hps_bridge',f'-Ptb_file_hps_bridge.H_HALF={h}',f'-Ptb_file_hps_bridge.C_HALF={c}','-o',str(exe),str(ROOT/'Hardware/atlas_ne2000_cdc_mailbox.sv'),str(ROOT/'Hardware/atlas_file_transport.sv'),os.environ.get("ATLAS_BRIDGE_SOURCE",str(ROOT/'Hardware/atlas_file_hps_bridge.sv')),str(ROOT/'Hardware/tb_file_hps_bridge.sv')],check=True)
   a=Bus([str(iv/'bin/vvp'),'-M',str(v),str(exe)])
   try:out[f'{h}:{c}']=run(a);print('PASS',h,c,out[f'{h}:{c}'],flush=True)
   finally:a.close()
 if args.report:args.report.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()

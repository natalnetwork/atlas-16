"""Diagnostic native software CRC and echo verification before ACK.
A test-only ROM links the receipt check at the complete-read boundary;
no physical address assignment or public SYS semantics.
"""
import argparse,hashlib,json,os,struct,subprocess,tempfile,zlib
from pathlib import Path
from test_atlas_file_guest_mmio import Peer,IDLE,FENCED
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,parse_image,BOOT,LEASE,BEGIN,CHUNK,COMMIT,RELEASE,CODE,decode,md
from test_atlas_file_rpc_arm import Fixture
def crc(data):return struct.pack('<I',zlib.crc32(data))
def mutate(original,offset,x,fix=True):
 q=bytearray(original);q[offset]^=x
 if fix:q[120:]=crc(q[:120])
 return bytes(q)
def flip_crc_value(raw,value):
 for i in range(120,124):
  for bit in range(8):
   if ((raw[i]>>bit)&1)==value:return mutate(raw,i,1<<bit,False)
 raise AssertionError('degenerate CRC fixture')
def run(vvp,exe,rom,host,root,*,positive_only=False):
 store=GenerationStore.initialize(root/'store',build_image({'A.TXT':b'a'}))
 f=Fixture(host,store);a=Peer([*vvp,str(exe),f'+rom={rom}']);rows=[];trace=hashlib.sha256()
 try:
  assert f.bind()[0]==0 and a.arm(BOOT,LEASE)['armed']
  def transaction(packet,alter=None,expect=1):
   prior=a.op(10,11);q=a.fill(packet);assert a.capture(q)==packet
   r=f.raw(packet,ingress=f.ingress(boot=q['boot'],lease=q['lease'],owner=q['owner']))
   sent=alter(r) if alter else r
   a.publish(sent)
   # software CRC in the actual native core; bound covers every bit.
   end=a.op(1,450000,2);assert end['result']==expect,end
   got=struct.pack('<62H',*(a.op(10,4380+i)['data'] for i in range(62)))
   assert end['fetches']-prior['fetches']==62 and end['reads']-prior['reads']==62
   if expect==1:assert end['state']==IDLE and got==r;trace.update(got)
   else:assert end['state']==FENCED and got==bytes(124)
   return r,end['retires']-prior['retires']
  bad,n=transaction(f.wire(BEGIN,name=b'bad.txt',offset=0,payload=md(b'')));assert decode(bad)['code']=='BAD_NAME';rows.append(['valid-error',n])
  data=b'crc and echo'
  r,n=transaction(f.wire(BEGIN,name=b'DOC.TXT',offset=len(data),payload=md(data)));t=decode(r)['txid'];rows.append(['begin',n])
  r,n=transaction(f.wire(CHUNK,txid=t,payload=data));rows.append(['chunk',n])
  r,n=transaction(f.wire(COMMIT,txid=t));assert decode(r)['outcome']=='COMMITTED';rows.append(['commit',n])
  r,n=transaction(f.wire(COMMIT,txid=t));rows.append(['duplicate',n]);assert f.saves==1
  r,n=transaction(f.wire(RELEASE,txid=t));rows.append(['release',n])
  pair=dict(rows=rows[:],wire_sha256=trace.hexdigest(),image_sha256=store.read().receipt.sha256)
  if positive_only:return pair
  # Independent real C service rebind per invalid response. Each bad reply
  # must be discarded/fenced before ACK, even with freshly recomputed CRC.
  faults=[('crc-bit',120,1,False),('data-bit',50,1,False),('first-word',0,1,True),('second-word',2,1,True),
          ('version',4,1,True),('operation',5,1,True),('boot',8,1,True),('epoch',16,1,True),('owner',20,1,True),
          ('status-code',6,128,True),('sign-code',7,128,True),('outcome',22,8,True),('state',23,4,True),
          ('txid-echo',24,1,True),('txid-high',26,1,True),('crc-one',-1,1,False),('crc-zero',-1,0,False)]
  for name,offset,x,repair in faults:
   a.op(8,0);a.op(8,7);f.lease+=1;assert f.bind()[0]==0 and a.arm(BOOT,f.lease)['armed']
   r,n=transaction(f.wire(BEGIN,name=b'NEXT.TXT',offset=1,payload=md(b'Z')));t=decode(r)['txid']
   r,n=transaction(f.wire(CHUNK,txid=t,payload=b'Z'),lambda raw:flip_crc_value(raw,x) if offset<0 else mutate(raw,offset,x,repair),2)
   assert f.revoke()==0 and f.saves==1;rows.append([name,n])
  # A corrupted COMMITTED response is an unknown-to-guest result,
  # not permission to retry; independent store verifies actual save.
  a.op(8,0);a.op(8,7);f.lease+=1;assert f.bind()[0]==0 and a.arm(BOOT,f.lease)['armed']
  r,n=transaction(f.wire(BEGIN,name=b'LOST.TXT',offset=0,payload=md(b'')));t=decode(r)['txid']
  r,n=transaction(f.wire(COMMIT,txid=t),lambda raw:mutate(raw,123,128,False),2)
  assert decode(r)['outcome']=='COMMITTED' and f.saves==2
  assert 'LOST.TXT' in {e.name for e in parse_image(store.read().image).entries}
  assert f.revoke()==0;rows.append(['lost-committed-crc',n])
  return dict(positive_frames=7+len(faults),rejected_frames=len(faults)+1,rows=rows,saves=f.saves,paired_positive=pair)
 finally:a.close();f.finish()
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'rtl';host=d/'fixture';rom=d/'rom';rawrom=d/'rawrom'
  from hackasm import first_pass,second_pass
  probe=(ROOT/'Tools/atlas_file_guest_probe.asm').read_text();fragment=Path(os.environ.get('ATLAS_RECEIPT_SOURCE',str(ROOT/'Tools/atlas_file_guest_receipt.asm'))).read_text()
  anchor='@3\nD=A\n@26304\nM=D\n@26305';assert probe.count(anchor)==1
  lines=probe.replace(anchor,fragment+'\n'+anchor).splitlines();binary=second_pass(lines,first_pass(lines))
  base=second_pass(probe.splitlines(),first_pass(probe.splitlines()))
  for target,words in ((rom,binary),(rawrom,base)):
   target.write_text(''.join(f'{int(x,2):04x}\n' for x in words)+'0000\n'*(32768-len(words)))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_guest_mmio','-o',str(exe),str(ROOT/'Hardware/hack_cpu.sv'),str(ROOT/'Hardware/atlas_file_transport.sv'),str(ROOT/'Hardware/atlas_file_guest_mmio.sv'),str(ROOT/'Hardware/tb_atlas_file_guest_mmio.sv')],check=True)
  subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-pthread','-I'+str(ROOT/'Software/tools'),str(ROOT/'Tools/atlas_file_rpc_process_fixture.c'),str(ROOT/'Software/tools/atlas_file_rpc.c'),'-lcrypto','-o',str(host)],check=True)
  (d/'verified').mkdir();(d/'baseline').mkdir()
  args=[str(iv/'bin/vvp'),'-M',str(ivl)]
  r=run(args,exe,rom,[str(host)],d/'verified');r['rom_words']=len(binary)
  raw=run(args,exe,rawrom,[str(host)],d/'baseline',positive_only=True)
  checked=r['paired_positive'];assert raw['wire_sha256']==checked['wire_sha256'] and raw['image_sha256']==checked['image_sha256']
  r['paired_cost']=[dict(name=x,raw=z,verified=w,delta=w-z) for (x,z),(y,w) in zip(raw['rows'],checked['rows'],strict=True) if x==y]
  assert len(r['paired_cost'])==6
  print(json.dumps(r,indent=2))
  if a.report:a.report.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()

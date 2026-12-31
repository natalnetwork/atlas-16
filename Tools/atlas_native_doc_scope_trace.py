"""Extract real instruction-model retirement and RTL mailbox observations.
Only initial active mode/bank and trusted external owner/binding are fixture
inputs. Replaying into the CPU-clock scope RTL is not full CPU RTL/CDC.
"""
from pathlib import Path
from test_atlas_file_transport import IDLE,FILL,QUEUED,READY
from atlas_native_document_lease import VLO,VHI
from atlas_native_document_sender import OP

FIELDS={3525,3526,2805,2806,3760,3761,3762,3763,*range(3732,3735),*range(3738,3745),*range(3764,3767),*range(3773,3779)}
class Trace:
 def __init__(self,case,path):
  self.c=case;self.m=case.m;self.f=Path(path).open('w');self.read=self.m.read;self.write=self.m.write;self.step=self.m.step;self.events=0
  self.m.read=self.on_read;self.m.write=self.on_write;self.m.step=self.on_step
  # The already authenticated launch is external to this scoped trace.
  for a in (2805,2806):self.record(write=1,addr=a,data=self.m.ram[a],pc=100,page=3)
 def record(self,*,retire=1,write=0,read=0,addr=0,data=0,value=0,pc=None,page=None,state=None,sub=0,ack=0,scope=-1,svc=-1,echo=-1):
  m=self.m;pc=m.pc if pc is None else pc;page=m.sel if page is None else page
  state=state or self.c.actual_rtl(10)
  ver=m.ram[VLO]+(m.ram[VHI]<<16);length=m.ram[3739] if scope==1 else 0
  fields=[retire,pc,page,write,read,addr,data,value,state['state'],state['cwords'],state['id'],state['armed'],state['fenced'],sub,ack,scope,svc,echo,ver,m.ram[2805],m.ram[2806],length]
  self.f.write(' '.join(map(str,fields))+'\n');self.events+=1
 def on_read(self,a):
  a&=32767;v=self.read(a);pc=self.m.pc
  if pc==self.m.labels['DOC_LEASE_VERIFY_ZERO'][1]+2:self.record(read=1,addr=a,value=v)
  elif 26320<=a<26328:self.record(read=1,addr=a,value=v,echo=1,svc=0)
  elif 26304<=a<=26309:self.record(read=1,addr=a,value=v,svc=1)
  return v
 def on_write(self,a,v):
  a&=32767;v&=65535;pc=self.m.pc
  if a==26304:
   pre=self.c.actual_rtl(10);role=self.m.ram[OP];self.write(a,v);post=self.c.actual_rtl(10)
   sub=int(v==2 and pre['state']==FILL and post['state']==QUEUED)
   ack=int(v==3 and pre['state']==READY and post['state']==IDLE)
   self.record(write=1,addr=a,data=v,state=pre,sub=sub,ack=ack,svc=1)
   if sub:self.record(retire=0,state=post,scope=role)
   if ack:self.record(retire=0,state=post,scope=4 if role==2 else 0)
   if v==4:self.record(retire=0,state=post,scope=0)
   return
  self.write(a,v)
  if a in FIELDS or 5500<=a<6012 or 14752<=a<16232:self.record(write=1,addr=a,data=v)
  elif 26304<=a<=26309:self.record(write=1,addr=a,data=v,svc=1)
 def on_step(self,word):
  pc=self.m.pc
  if pc in [self.m.labels[k][1] for k in ('DOC_LEASE_SCRUB','DOC_LEASE_SCRUBBED','WRITER_GATE_DONE','WRITER_GATE_TRAP','WRITER_GATE_STOP')]:
   self.record(scope=3 if pc==self.m.labels['WRITER_GATE_DONE'][1] else 0 if pc in (self.m.labels['WRITER_GATE_TRAP'][1],self.m.labels['WRITER_GATE_STOP'][1]) else -1)
  self.step(word)
 def retire_return(self):
  m=self.m;assert m.pc==m.labels['WRITER_GATE_DONE'][1]
  m.step(m.rom[m.pc]);m.steps+=1
  self.record(retire=0,scope=3)
 def retire_stop(self):
  m=self.m;assert m.pc==m.labels['WRITER_GATE_STOP'][1]
  m.step(m.rom[m.pc]);m.steps+=1
  self.record(retire=0,scope=0)
 def close(self):
  self.m.read=self.read;self.m.write=self.write;self.m.step=self.step;self.f.close()
  print('actual native retired scope trace events',self.events,flush=True)

#!/usr/bin/env python3
"""Read-only dynamic staging liveness audit. Not an allocation or proof of arbitrary paths."""
import argparse,collections,json
from pathlib import Path
import audit_atlas_writer_receipt_hooks as hooks
LOW,HIGH=5500,6011
Original=hooks.Trace
instances=[]
poison_enabled=False
class Trace(Original):
 def __init__(self,*a):
  super().__init__(*a);self.draw=None;self.after=None;self.results=[];self.totals=collections.Counter();instances.append(self)
 def step_native(self):
  name=self.watch.get((self.sel if self.pc>=24576 else None,self.pc))
  if name=='SHELL_APP_GUI_DRAW':
   assert self.draw is None
   self.draw=dict(phase=self.phase,inside_reads=0,inside_writes=0,first_after_reads=set(),first_after_writes=set(),changed=set(),start=self.steps)
   self.after=None
   if poison_enabled:self.ram[LOW:HIGH+1]=[0x5aa5^(i*31&65535) for i in range(HIGH-LOW+1)]
  if name=='SHELL_APP_GUI_OK':
   assert self.draw is not None
   self.draw['retirements']=self.steps-self.draw.pop('start');self.results.append(self.draw);self.after=self.draw;self.draw=None
   if poison_enabled:self.ram[LOW:HIGH+1]=[0]*(HIGH-LOW+1)
  super().step_native()
 def access(self,a,write):
  a&=32767
  if LOW<=a<=HIGH:
   self.totals[(self.phase,'writes' if write else 'reads')]+=1
   if self.draw is not None:
    self.draw['inside_writes' if write else 'inside_reads']+=1
    self.draw['changed'].add(a)
   if self.after is not None:
    if a not in self.after['first_after_reads'] and a not in self.after['first_after_writes']:
     self.after['first_after_writes' if write else 'first_after_reads'].add(a)
 def read(self,a):
  self.access(a,False);return super().read(a)
 def write(self,a,v):
  self.access(a,True);super().write(a,v)
def run(poison=False):
 global poison_enabled
 poison_enabled=poison;instances.clear();hooks.Trace=Trace
 try:base=hooks.run()
 finally:hooks.Trace=Original
 assert len(instances)==1;cpu=instances[0];assert cpu.draw is None and len(cpu.results)==4
 result=dict(rom_sha256=base['rom_sha256'],candidate_range=[LOW,HIGH],observed=[],phase_accesses={},reservation_proven=False)
 for d in cpu.results:
  result['observed'].append({k:len(v) if isinstance(v,set) else v for k,v in d.items()})
 for (phase,kind),count in sorted(cpu.totals.items()):result['phase_accesses'].setdefault(phase,{})[kind]=count
 print('STAGING_AUDIT',json.dumps(result,sort_keys=True),flush=True)
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',type=Path);p.add_argument('--poison',action='store_true');a=p.parse_args();r=run(a.poison)
 if a.check:assert json.loads(a.check.read_text())==r;print('PASS pinned staging audit; synthetic poison/scrub' if a.poison else 'PASS pinned staging audit',flush=True)

#!/usr/bin/env python3
"""Observed exact native reserved-bank access PCs, not authorization.

Runs the demonstrated 26-key, 3-font guard candidate with instrumentation.
A future hardware scope must prove that every authorized site and entry
has the required independent lifetime/context; a trace alone is not it.
"""
import argparse,collections,json
from pathlib import Path
import test_atlas_writer_tail_continuous as trial
from test_atlas_writer_tail_continuous import Trace
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT
PIN='e140341e943bbd49e6b1f1a963d01f6385a9eddff5d09053d55da43827eb3a5d'
# Independently compare every observed access to the intended span, not
# just aggregate minima/maxima. Front here is observed *guest* state;
# neither it nor the native phase markers constitute hardware authority.
POLICY={
 (2,30629,'read',0xfc10):(0,7),
 (2,30651,'read',0xfc10):(32,87),
 (2,30673,'read',0xfc10):(8,15),
 (2,30695,'read',0xfc10):(88,143),
 (2,31363,'read',0xf4d0):(200,2202),
 (4,28291,'write',0xe308):(0,7),
 (4,28313,'write',0xe308):(32,87),
 (4,28348,'read',0xf4d0):(0,7),
 (4,28372,'read',0xf4d0):(32,87),
 (4,28748,'write',0xe308):(200,2202),
 (4,28785,'read',0xf4d0):(200,2202),
}
sites=collections.defaultdict(list)
class Audit(Trace):
 def observe_reserved(self,a,wr):
  a&=32767
  if 28672<=a<=32767 and self.bank&0x3fff==222:
   page=self.sel;pc=self.pc;assert page in (2,4) and pc>=24576
   inst=self.rom[pc+8192*page]
   assert inst>>13==7 and (inst&8 if wr else inst&0x1000)
   key=(page,pc,'write' if wr else 'read',inst)
   assert key in POLICY,key
   assert (self.ram[GATE_BUSY],self.ram[EVENT])==({2:(13,25),4:(12,24)}[page])
   front=self.ram[13722];assert front in (0,1)
   lo,hi=POLICY[key]
   if page==4 and lo<200:
    delta=(8 if lo==0 else 56)*front;lo+=delta;hi+=delta
   offset=a-28672;assert lo<=offset<=hi,(key,front,offset,lo,hi)
   sites[key].append(offset)
 def read(self,a):
  self.observe_reserved(a,False);return super().read(a)
 def write(self,a,v):
  self.observe_reserved(a,True);super().write(a,v)
def run(out):
 original=trial.Trace
 sites.clear()
 try:trial.Trace=Audit;trial.run()
 finally:trial.Trace=original
 rows=[]
 for (page,pc,op,inst),offsets in sorted(sites.items()):
  rows.append(dict(page=page,pc=pc,operation=op,instruction=f'0x{inst:04x}',observations=len(offsets),min_offset=min(offsets),max_offset=max(offsets)))
 print(json.dumps(rows,indent=2));assert set(sites)==set(POLICY);assert sum(len(v) for v in sites.values())==110044
 result=dict(source_rom_sha256=PIN,observed_only=True,actual_allocation=False,sites=rows)
 if out:
  with out.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
 print('PASS observed exact reserved access sites',len(rows),sum(len(v) for v in sites.values()),'native operations; no hardware authority')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);run(p.parse_args().out)

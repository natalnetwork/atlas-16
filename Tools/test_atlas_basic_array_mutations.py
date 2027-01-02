#!/usr/bin/env python3
"""Reject compiling array codegen faults without executing any source on host."""
import importlib.util,tempfile,sys
from pathlib import Path
from test_atlas_basic import array_cases,array_fault_cases,run,ProgramError
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'Software/sdk/atlas_basic.py'
def check(compile_source):
 for src,value,out in array_cases():
  r=run(compile_source(src),api=True)
  assert (r.value,r.output)==(value,out),src
 for src in array_fault_cases():
  try:run(compile_source(src),api=True)
  except ProgramError as e:assert e.code=='ATX_STACK',(src,e.code)
  else:raise AssertionError('missing transactional fault: '+src)
def main():
 from atlas_basic import compile_source
 check(compile_source)
 original=SOURCE.read_text()
 mutations=(
  ("self.push(count^0x8000);self.compare('<')","self.push(count^0x8000);self.compare('<=')","off-by-one bound"),
  ("self.dup();self.push(0x8000);self.xor()\n        self.push(count^0x8000)","self.dup()\n        self.push(count)","signed negative index admitted"),
  ("self.dup();self.push(mid);self.compare('<')","self.dup();self.push(mid+1);self.compare('<')","misrouted dynamic index"),
  ("base=self.next_user_slot;self.next_user_slot+=count","base=self.next_user_slot;self.next_user_slot+=1","overlapping array and scalar locals"),
 )
 with tempfile.TemporaryDirectory() as td:
  for i,(old,new,label) in enumerate(mutations):
   assert original.count(old)==1,old
   p=Path(td)/f'mutant_{i}.py';modified=original.replace(old,new)
   compile(modified,str(p),'exec');p.write_text(modified)
   spec=importlib.util.spec_from_file_location(f'array_mutant_{i}',p)
   m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
   try:check(m.compile_source)
   except (AssertionError,ProgramError,m.BasicError):print('PASS compiling mutation rejected:',label)
   else:raise AssertionError('mutation survived: '+label)
 print('PASS baseline array fixture and all four compiling mutations')
if __name__=='__main__':main()

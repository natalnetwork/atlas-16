#!/usr/bin/env python3
"""Executable codegen regressions for compact bounds and shared DRAW."""
import importlib.util,tempfile
from pathlib import Path
import test_atlas_basic_app_compact_bounds as bounds
import test_atlas_basic_app_shared_draw as draw
from test_atx3_native_event import assembled,ROOT
SOURCE=ROOT/'Software/sdk/atlas_basic_app.py'
def main():
 original=SOURCE.read_text();r,l=assembled()
 variants=[
  (bounds,'negative index admitted','self.dup();self.push(32768);self.xor();self.push(n^32768)','self.dup();self.push(n)'),
  (bounds,'exclusive upper bound weakened','self.compare("<=" if inclusive else "<")\n            self.range_faults','self.compare("<=")\n            self.range_faults'),
  (bounds,'range fault skipped','self.range_faults.append(self.jump_if_zero());return','self.drop();return'),
  (draw,'mixed shared and split DRAW allowed','if shared and (("DRAW","TEXT") in sections or ("DRAW","GUI") in sections):','if False and shared:'),
  (draw,'shared DRAW accepted for single mode','if flags!=BOTH:raise BasicError(f"line {num}: DRAW BOTH requires APP BOTH")','if False:raise BasicError(f"line {num}: DRAW BOTH requires APP BOTH")'),
 ]
 with tempfile.TemporaryDirectory() as td:
  for i,(test,label,old,new) in enumerate(variants):
   assert original.count(old)==1,label
   p=Path(td)/f'mutant{i}.py';code=original.replace(old,new);compile(code,str(p),'exec');p.write_text(code)
   spec=importlib.util.spec_from_file_location(f'app_mutant{i}',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
   previous=test.compile_app;test.compile_app=m.compile_app
   try:test.run_cases(r,l)
   except (AssertionError,ValueError):print('PASS compiling mutation rejected:',label,flush=True)
   else:raise AssertionError('mutation survived '+label)
   finally:test.compile_app=previous
if __name__=='__main__':main()

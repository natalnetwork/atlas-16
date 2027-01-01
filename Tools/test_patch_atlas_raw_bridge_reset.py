#!/usr/bin/env python3
"""Stage-only regression against the actual pinned pre-R7 source."""
import json,shutil,sys,tempfile
from pathlib import Path
from patch_atlas_raw_bridge_reset import PINS,CORE,HEADER,HPS,patch,sha
s=Path(sys.argv[1]);name='atlas16-source-manifest.json'
def fixture(d):
 for n in [*PINS,name]:
  p=d/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(s/n,p)
def refuse(f):
 try:f()
 except (ValueError,OSError):return
 raise AssertionError('drift accepted')
with tempfile.TemporaryDirectory() as td:
 d=Path(td)/'good';fixture(d);r=patch(d)
 for n in PINS:
  assert sha(d/n)==(r['patched_files'][n] if n in (CORE,HEADER,HPS) else PINS[n])
 assert json.loads((d/name).read_text())['bridge_patch']['patched_files'][HPS]==sha(d/HPS)
 refuse(lambda:patch(d))
 for i,n in enumerate(PINS):
  d=Path(td)/str(i);fixture(d);f=d/n;f.write_bytes(f.read_bytes()+b'\n');before={k:sha(d/k) for k in [*PINS,name]};refuse(lambda:patch(d));assert before=={k:sha(d/k) for k in before}
print('PASS eight source-profile groups including duplicate and six drift refusals')

#!/usr/bin/env python3
"""Exact passive manager patch source drift refusal."""
import json,shutil,sys,tempfile
from pathlib import Path
from patch_atlas_manager_readback import SOURCE,HEADER,PIN,patch
from prepare_atlas_protected_kernel import sha
s=Path(sys.argv[1]);name='atlas16-source-manifest.json'
def fixture(d):
 for n in (SOURCE,name):
  p=d/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(s/n,p)
 (d/HEADER).parent.mkdir(parents=True)
def refuse(f):
 try:f()
 except (ValueError,OSError):return
 raise AssertionError('wrong manager stage admitted')
with tempfile.TemporaryDirectory() as td:
 d=Path(td)/'good';fixture(d);r=patch(d);assert r['source_pin']==PIN and sha(d/SOURCE)==r['patched_sha256'] and sha(d/HEADER)==r['header_sha256'];refuse(lambda:patch(d))
 d=Path(td)/'drift';fixture(d);f=d/SOURCE;f.write_bytes(f.read_bytes()+b'\n');h=sha(f);refuse(lambda:patch(d));assert sha(f)==h and not (d/HEADER).exists()
 d=Path(td)/'no_raw';fixture(d);m=json.loads((d/name).read_text());m.pop('raw_bridge_reset');(d/name).write_text(json.dumps(m));refuse(lambda:patch(d))
print('PASS manager exact source, repeat, source drift and missing prerequisite cases')

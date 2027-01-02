#!/usr/bin/env python3
"""Validate only the allowed per-image challenge delta, no hardware action."""
import argparse,hashlib,json,tempfile,copy
from pathlib import Path
from build_atlas_r12_aperture_preflight import validate_supervised_source,TOKEN_PATH,FIXTURE_MANIFEST
from stage_atlas_r12_lw_control import plan

def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('fixture',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  files,m=plan(a.parent,'1234567890ABCDEF') # synthetic, never used physically
  for n,b in files.items():
   f=d/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
  mf=d/FIXTURE_MANIFEST;mf.write_text(json.dumps(m,sort_keys=True,indent=2)+'\n')
  token_sha=validate_supervised_source(d,a.fixture)
  assert token_sha==sha(files[TOKEN_PATH])
  for key,wrong in [('physical_access_allowed',True),('operator_setup_qualified',True),('source_only',False),('profile','other')]:
   q=copy.deepcopy(m);q[key]=wrong;mf.write_text(json.dumps(q))
   try:validate_supervised_source(d,a.fixture)
   except ValueError:pass
   else:raise AssertionError(key)
  mf.write_text(json.dumps(m));header=d/TOKEN_PATH
  for token in ('278A4E6C98B1DF30','0000000000000000','abcdef0123456789','1'*17):
   b=f'#define ATLAS_R12_TEST_TOKEN "{token}"\n'.encode();header.write_bytes(b)
   q=copy.deepcopy(m);q['outputs'][TOKEN_PATH]=sha(b);mf.write_text(json.dumps(q))
   try:validate_supervised_source(d,a.fixture)
   except ValueError:pass
   else:raise AssertionError(token)
  header.write_bytes(files[TOKEN_PATH]);q=copy.deepcopy(m)
  other=next(n for n in files if n!=TOKEN_PATH);q['outputs'][other]='0'*64;mf.write_text(json.dumps(q))
  try:validate_supervised_source(d,a.fixture)
  except ValueError:pass
  else:raise AssertionError('other source delta')
 print('PASS supervised source contract, 9 hostile or ambiguous substitutions refused')
if __name__=='__main__':main()

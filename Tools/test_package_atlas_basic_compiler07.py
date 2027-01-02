#!/usr/bin/env python3
"""Verify BASIC 0.7 kit adds only two compiled disk entries; 0.6 stays immutable."""
import argparse,base64,sys,tempfile,zipfile
from pathlib import Path
from package_atlas_basic_compiler07 import package,BASE,KIT,BASE_SHA,EXAMPLES,sha,ROOT
from atlasfs import parse_image
from atlas_basic_07 import compile_source
def unpack(p,prefix):
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None and all(n.startswith(prefix) for n in z.namelist())
  files={n.removeprefix(prefix):z.read(n) for n in z.namelist()}
 manifest=files.pop('SHA256SUMS.txt').decode().splitlines()
 assert manifest==[f'{sha(b)}  {n}' for n,b in sorted(files.items())]
 return files
def check(base,kit):
 assert sha(base.read_bytes())==BASE_SHA
 old,new=unpack(base,BASE),unpack(kit,KIT)
 assert new['Atlas16-BASIC-Compiler-Test.html']==old['Atlas16-BASIC-Compiler-Test.html'].replace(base64.b64encode(old['BASICCC.IMG']),base64.b64encode(new['BASICCC.IMG']),1)
 before={e.name:e.data for e in parse_image(old['BASICCC.IMG']).entries}
 after={e.name:e.data for e in parse_image(new['BASICCC.IMG']).entries}
 assert len(before)==91 and len(after)==93 and all(after[n]==b for n,b in before.items())
 assert set(after)-set(before)=={n+'.ATX' for n in EXAMPLES}
 for short,(src,_,_) in EXAMPLES.items():
  assert new['examples/'+short+'.BAS']==(ROOT/'Software/sdk'/src).read_bytes()
  assert new['examples/'+short+'.ATX']==compile_source(new['examples/'+short+'.BAS'].decode())==after[short+'.ATX']
 changed={n for n in old if old[n]!=new[n]}
 assert changed=={'Atlas16-BASIC-Compiler-Test.html','BASICCC.IMG','START-HIER.txt','sdk/atlas_basic.py'}
 assert new['sdk/atlas_basic.py']==(ROOT/'Software/sdk/atlas_basic_07.py').read_bytes()
 assert 'PC-Crosscompiler' in new['START-HIER.txt'].decode()
def main():
 a=argparse.ArgumentParser();a.add_argument('base',type=Path);args=a.parse_args()
 with tempfile.TemporaryDirectory() as td:
  one=Path(td)/'one.zip';two=Path(td)/'two.zip'
  h=package(args.base,one);assert h==package(args.base,two)
  assert one.read_bytes()==two.read_bytes();check(args.base,one)
  try:package(args.base,one)
  except ValueError:pass
  else:raise AssertionError('overwrite accepted')
  assert sha(one.read_bytes())==h and sha(args.base.read_bytes())==BASE_SHA
  corrupt=Path(td)/'corrupt.zip';corrupt.write_bytes(args.base.read_bytes()+b'X')
  rejected=Path(td)/'rejected.zip'
  try:package(corrupt,rejected)
  except ValueError:pass
  else:raise AssertionError('altered base accepted')
  assert not rejected.exists()
  print('PASS 91 retained / 93 entries, exact runtime, two new examples, immutable base, reproducible ZIP',h)
if __name__=='__main__':main()

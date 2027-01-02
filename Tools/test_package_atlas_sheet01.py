#!/usr/bin/env python3
"""Exact test kit, native JS core and byte-preservation verification."""
import argparse,base64,subprocess,tempfile,zipfile
from pathlib import Path
from package_atlas_sheet01 import BASE,KIT,BASE_SHA,ROOT,package,sha
from atlasfs import parse_image
from atlas_basic_app import compile_app
def read(p,prefix):
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None and all(n.startswith(prefix) and '..' not in n.split('/') for n in z.namelist())
  f={n.removeprefix(prefix):z.read(n) for n in z.namelist()}
 assert f.pop('SHA256SUMS.txt').decode().splitlines()==[f'{sha(b)}  {n}' for n,b in sorted(f.items())]
 return f
def main():
 a=argparse.ArgumentParser();a.add_argument('base',type=Path);a.add_argument('kit',type=Path);a.add_argument('--capture',type=Path);args=a.parse_args()
 assert sha(args.base.read_bytes())==BASE_SHA
 old,new=read(args.base,BASE),read(args.kit,KIT)
 prior={e.name:e.data for e in parse_image(old['BASICCC.IMG']).entries};after={e.name:e.data for e in parse_image(new['BASICCC.IMG']).entries}
 assert len(prior)==93 and len(after)==94 and all(after[n]==b for n,b in prior.items())
 assert after['SHEET.ATX']==new['examples/SHEET.ATX']==compile_app(new['examples/SHEET.BAS'].decode(),compact_bounds=True)
 assert new['Atlas16-Sheet-Test.html']==old['Atlas16-BASIC-Compiler-Test.html'].replace(base64.b64encode(old['BASICCC.IMG']),base64.b64encode(new['BASICCC.IMG']),1)
 assert {n for n in old if n in new and old[n]!=new[n]}=={'BASICCC.IMG','START-HIER.txt','sdk/atlas_basic.py','sdk/atlas_basic_app.py'}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);one=d/'repeat.zip';package(args.base,one);assert one.read_bytes()==args.kit.read_bytes()
  try:package(args.base,one)
  except ValueError:pass
  else:raise AssertionError('overwrite accepted')
  hp=d/'sheet.html';dp=d/'disk.img';hp.write_bytes(new['Atlas16-Sheet-Test.html']);dp.write_bytes(new['BASICCC.IMG'])
  subprocess.run(['node',str(ROOT/'Software/simulator/test_sheet01_core.cjs'),str(hp),str(dp),*([str(args.capture.resolve())] if args.capture else [])],check=True,timeout=240)
  assert dp.read_bytes()==new['BASICCC.IMG']
 print('PASS deterministic kit, protected 93 original entries + one app, native core')
if __name__=='__main__':main()

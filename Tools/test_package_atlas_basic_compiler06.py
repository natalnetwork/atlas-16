#!/usr/bin/env python3
"""Verify the offline compiler test kit against the pinned SDK32 image."""
import argparse,base64,hashlib,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'Software/tools'),str(ROOT/'Software/sdk')]
from atlasfs import parse_image
from atlas_program import run,ProgramError
from atlas_basic_06 import compile_source
SDK='49e9c195fd22e5977923624c9ddb3a8ae27a82dd79dca52c15b3fb32af53d69a'
BASE='Atlas-Native-App-SDK-0.32/'
KIT='Atlas-BASIC-Compiler-0.6-Testkit/'
EXAMPLES={
 'BCHELLO':('HELLO.BAS',42,b'HELLO ATLAS16\n'),
 'BCCOUNT':('COUNT.BAS',42,b'0\n1\n2\n30\n4\n'),
 'BCDIV':('DIVDEMO.BAS',42,b'4\n-4\n9\n'),
 'BCMOD':('MOD.BAS',42,b'1\n-1\n1\n4\n6\n'),
 'BCFOR':('FORDEMO.BAS',5,b'Atlas BASIC\n1\n3\n5\nDONE\n'),
 'BCZERO':('DIVZERO.BAS',None,None),
 'BCSTEP0':('FORZERO.BAS',None,None),
}
def sha(x):return hashlib.sha256(x).hexdigest()
def check(sdk,kit):
 assert sha(sdk.read_bytes())==SDK
 with zipfile.ZipFile(sdk) as z:
  old=z.read(BASE+'APPS32.IMG');html=z.read(BASE+'Atlas16-Desktop-Runtime-0.38.html')
 with zipfile.ZipFile(kit) as z:
  assert z.testzip() is None
  allfiles={n.removeprefix(KIT):z.read(n) for n in z.namelist()}
  assert all(n.startswith(KIT) for n in z.namelist())
  manifest=allfiles.pop('SHA256SUMS.txt').decode().splitlines()
  assert len(manifest)==len(allfiles)
  for row in manifest:
   digest,n=row.split('  ',1);assert sha(allfiles[n])==digest
  disk=allfiles['BASICCC.IMG']
  runtime=allfiles['Atlas16-BASIC-Compiler-Test.html']
  assert runtime==html.replace(b'APPS32',b'BASICCC').replace(base64.b64encode(old),base64.b64encode(disk),1)
  before={e.name:e.data for e in parse_image(old).entries}
  after={e.name:e.data for e in parse_image(disk).entries}
  assert len(before)==84 and all(after[n]==v for n,v in before.items())
  assert set(after)-set(before)=={n+'.ATX' for n in EXAMPLES}
  for n,(source,value,output) in EXAMPLES.items():
   s=allfiles['examples/'+n+'.BAS'];raw=allfiles['examples/'+n+'.ATX']
   assert s==(ROOT/'Software/sdk'/source).read_bytes()
   assert raw==compile_source(s.decode('ascii'))==after[n+'.ATX']
   if value is None:
    try:run(raw,api=True)
    except ProgramError as exc:assert exc.code=='ATX_STACK'
    else:raise AssertionError(n)
   else:
    r=run(raw,api=True);assert (r.value,r.output)==(value,output)
  assert allfiles['sdk/atlas_basic.py']==(ROOT/'Software/sdk/atlas_basic_06.py').read_bytes()
  assert 'Kein FPGA' in allfiles['START-HIER.txt'].decode()
 print('PASS exact runtime/image, 84 retained entries, 7 compiled examples, manifest')
def main():
 a=argparse.ArgumentParser();a.add_argument('sdk',type=Path);args=a.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);one=d/'one.zip';two=d/'two.zip'
  cmd=[sys.executable,str(ROOT/'Tools/package_atlas_basic_compiler06.py'),str(args.sdk)]
  for out in (one,two):subprocess.run(cmd+[str(out)],check=True)
  check(args.sdk,one)
  assert one.read_bytes()==two.read_bytes()
  old=one.read_bytes()
  assert sha(old)=='69430e1be88d633e0cc3f33de5cb9af1cd32967b3aa4b5314c327ffefe04bfad'
  assert subprocess.run(cmd+[str(one)],capture_output=True).returncode!=0
  assert one.read_bytes()==old
  print('PASS reproducible archive; no overwrite')
if __name__=='__main__':main()

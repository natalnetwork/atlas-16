#!/usr/bin/env python3
"""Test the exact 0.7 ZIP in the packaged JavaScript core with actual guest ROM."""
import argparse,hashlib,json,subprocess,tempfile,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/simulator'))
# No browser or websocket dependency for this core-only test.
SHA='b3318ed93a602ac3482524acf10f22dc584da7596dee2f9a3b5bcd8fdb8c6a89'
KIT='Atlas-BASIC-Compiler-0.7-Testkit/'
EXAMPLES=[
 ('BCHELLO',42,b'HELLO ATLAS16\n'),('BCCOUNT',42,b'0\n1\n2\n30\n4\n'),('BCDIV',42,b'4\n-4\n9\n'),
 ('BCMOD',42,b'1\n-1\n1\n4\n6\n'),('BCFOR',5,b'Atlas BASIC\n1\n3\n5\nDONE\n'),
 ('BCZERO',None,None),('BCSTEP0',None,None),('BCARRAY',55,b'Squares:\n0\n1\n4\n9\n16\n25\nSum:\n55\n'),('BCARRERR',None,None)]
CUSTOM='DIM A(3)\nFOR I = 0 TO 2\nA(I)=I*20+10\nPRINT A(I)\nNEXT I\nEXIT 42\n'
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('archive',type=Path);args=a.parse_args()
 assert hashlib.sha256(args.archive.read_bytes()).hexdigest()==SHA
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  with zipfile.ZipFile(args.archive) as z:
   for n in z.namelist():
    assert n.startswith(KIT) and '..' not in n.split('/')
    p=d/n.removeprefix(KIT);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
  (d/'WELT.BAS').write_text(CUSTOM)
  original=(d/'BASICCC.IMG').read_bytes()
  subprocess.run([sys.executable,'sdk/atlas_basic.py','WELT.BAS','WELT.ATX'],cwd=d,check=True)
  subprocess.run([sys.executable,'sdk/atlasfs.py','copy','BASICCC.IMG','MYDISK.IMG','WELT.ATX=WELT.ATX'],cwd=d,check=True)
  (d/'expected.json').write_text(json.dumps({'examples':[(n,v,list(o) if o is not None else None) for n,v,o in EXAMPLES]}))
  subprocess.run(['node',str(ROOT/'Software/simulator/test_basic_compiler07_core.cjs'),str(d/'Atlas16-BASIC-Compiler-Test.html'),str(d/'BASICCC.IMG'),str(d/'MYDISK.IMG'),str(d/'expected.json')],check=True,timeout=240)
  assert (d/'BASICCC.IMG').read_bytes()==original
if __name__=='__main__':main()

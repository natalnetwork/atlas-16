#!/usr/bin/env python3
"""Build BASIC 0.7 offline PC kit from an exact, immutable BASIC 0.6 kit."""
import argparse,base64,hashlib,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'Software/tools'),str(ROOT/'Software/sdk')]
from atlasfs import parse_image,update_copy
from atlas_basic_07 import compile_source
from atlas_program import run,ProgramError
from package_atlas_basic_compiler06 import sha,require
BASE_SHA='69430e1be88d633e0cc3f33de5cb9af1cd32967b3aa4b5314c327ffefe04bfad'
BASE='Atlas-BASIC-Compiler-0.6-Testkit/'
KIT='Atlas-BASIC-Compiler-0.7-Testkit/'
EXAMPLES={
 'BCARRAY':('ARRAY.BAS',55,b'Squares:\n0\n1\n4\n9\n16\n25\nSum:\n55\n'),
 'BCARRERR':('ARRERR.BAS',None,None),
}
def package(base,out):
 require(not out.exists() and not out.is_symlink(),'output exists; refusing overwrite')
 require(sha(base.read_bytes())==BASE_SHA,'wrong BASIC 0.6 source archive')
 with zipfile.ZipFile(base) as z:
  require(z.testzip() is None,'bad archive')
  require(all(n.startswith(BASE) and '..' not in n.split('/') for n in z.namelist()),'unexpected path')
  files={n.removeprefix(BASE):z.read(n) for n in z.namelist()}
 manifest=files.pop('SHA256SUMS.txt').decode().splitlines()
 require(manifest==[f'{sha(b)}  {n}' for n,b in sorted(files.items())],'base manifest mismatch')
 old=files['BASICCC.IMG'];original={e.name:e.data for e in parse_image(old).entries}
 require(len(original)==91,'base disk count')
 updates={}
 for short,(name,value,output) in EXAMPLES.items():
  source=(ROOT/'Software/sdk'/name).read_bytes()
  program=compile_source(source.decode('ascii'))
  try:
   r=run(program,api=True)
   require((r.value,r.output)==(value,output),'example result mismatch')
  except ProgramError as e:require(value is None and e.code=='ATX_STACK','unexpected example fault')
  updates[short+'.ATX']=program;files['examples/'+short+'.BAS']=source;files['examples/'+short+'.ATX']=program
 disk=update_copy(old,updates)
 require({e.name:e.data for e in parse_image(disk).entries}==dict(original,**updates),'file mutation')
 html=files['Atlas16-BASIC-Compiler-Test.html']
 require(html.count(base64.b64encode(old))==1,'base HTML binding')
 files['Atlas16-BASIC-Compiler-Test.html']=html.replace(base64.b64encode(old),base64.b64encode(disk),1)
 files['BASICCC.IMG']=disk;files['sdk/atlas_basic.py']=(ROOT/'Software/sdk/atlas_basic_07.py').read_bytes()
 for name in ('atlas_basic_batch_array_v1.md','atlas_basic_batch_array_cycles_v1.json'):
  files['Handbuch/'+name]=(ROOT/'Spec'/name).read_bytes()
 start=files['START-HIER.txt'].decode().replace('Crosscompiler 0.6','Crosscompiler 0.7').replace('sieben neue','neun neue')
 start=start.replace('   Die Ausgaben stehen', '       RUN BCARRAY.ATX  -> Squares, 0,1,4,9,16,25, Sum,55; RUN OK 0x0037\n   Die Ausgaben stehen')
 start=start.replace('RUN BCZERO.ATX / RUN BCSTEP0.ATX', 'RUN BCZERO.ATX / RUN BCSTEP0.ATX / RUN BCARRERR.ATX')
 start=start.replace('Das ist ein PC-Crosscompiler', 'NEU: DIM A(6) reserviert sechs 16-Bit-Zahlen (A(0)..A(5)).\n   Indexwerte werden geprüft; dynamische DIM-Größen und erneutes DIM\n   sind in diesem Compiler noch nicht möglich.\n\nDas ist ein PC-Crosscompiler')
 require('Crosscompiler 0.7' in start and 'BCARRAY.ATX' in start and 'BCARRERR.ATX' in start,'guide update')
 files['START-HIER.txt']=start.encode()
 files['SHA256SUMS.txt']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(files.items())).encode()
 with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(files.items()):
   i=zipfile.ZipInfo(KIT+n,date_time=(2027,1,2,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED
   i.external_attr=0o100644<<16;z.writestr(i,b,compresslevel=9)
 return sha(out.read_bytes())
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('base',type=Path);a.add_argument('out',type=Path);args=a.parse_args()
 print('SHA256',package(args.base,args.out))
if __name__=='__main__':main()

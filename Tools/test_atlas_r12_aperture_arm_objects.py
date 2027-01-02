#!/usr/bin/env python3
"""Replay actual R11 compiler arguments for exact R12 mapping sources."""
import argparse,hashlib,json,os,re,shlex,subprocess
from pathlib import Path
from stage_atlas_r12_aperture import PINS,BASE_MANIFEST
CONFIG='6b050ae7ac1fe8237fd13ff6a42fdd1213bcc195d36ba51c2683b66d82fff957'
CC='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser()
 for n in ('source','parent','build','cross','out'):p.add_argument(n,type=Path)
 a=p.parse_args();src,old,build,cross,out=(getattr(a,n).resolve() for n in ('source','parent','build','cross','out'))
 cc=cross/'usr/bin/arm-linux-gnueabihf-gcc-14'
 assert sha(build/'.config')==CONFIG and sha(cc)==CC and not out.exists()
 m=json.loads((src/'atlas16-r12-aperture-manifest.json').read_text())
 assert m['base_pins']==PINS and m['parent_manifest_sha256']==BASE_MANIFEST and not m['physical_access_allowed']
 for name,h in m['outputs'].items():assert sha(src/name)==h
 for name,h in PINS.items():assert sha(old/name)==h
 env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
 out.mkdir();result={}
 for name in PINS:
  if not name.endswith('.c'):continue
  stem=Path(name).stem;obj=out/(stem+'.o')
  command=(build/Path(name).parent/('.'+stem+'.o.cmd')).read_text().splitlines()[0].split(' := ',1)[1]
  args=shlex.split(command)
  assert args[0]==str(cc) and args[-4:-2]==['-c','-o'] and args[-1]==str(old/name)
  assert not any(x in args for x in (';','&&','||','|','>','<'))
  flags=[x.replace(str(old),str(src)) for x in args[1:-4] if not x.startswith('-Wp,-MMD,')]
  subprocess.run([str(cc),*flags,'-DCONFIG_ATLAS16_R12_APERTURE_GUARD=1','-c','-o',str(obj),str(src/name)],cwd=build,env=env,check=True)
  nm=subprocess.check_output([str(cross/'usr/bin/arm-linux-gnueabihf-nm'),str(obj)],env=env,text=True)
  if stem=='ioremap':
   for symbol in ('atlas_r12_map_span','atlas_r12_map_pfn','atlas_r12_map_guard_clean'):
    assert re.search(r'\bT '+symbol+'$',nm,re.M)
  else:
   assert ' U atlas_r12_map_' in nm
  result[stem]=sha(obj)
  print('actual ARM object',stem,result[stem])
 (out/'report.json').write_text(json.dumps({'object_sha256':result,'source_manifest_sha256':sha(src/'atlas16-r12-aperture-manifest.json'),
    'config_parent_sha256':CONFIG,'physical_access_allowed':False,'target_linked':False},indent=2,sort_keys=True)+'\n')
 print('PASS actual five mapping policy objects; configuration opt-in only, no link or physical access')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Compile all source-only R12 LW controlled fixture objects, no link or boot."""
import argparse,hashlib,json,os,shlex,subprocess,re
from pathlib import Path
from stage_atlas_r12_lw_control import PINS,PARENT
from stage_atlas_r10_kernel import D,OBS
def main():
 p=argparse.ArgumentParser()
 for n in ('source','parent','build','cross','out'):p.add_argument(n,type=Path)
 a=p.parse_args();src,old,b,c,out=(getattr(a,n).resolve() for n in ('source','parent','build','cross','out'))
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();cc=c/'usr/bin/arm-linux-gnueabihf-gcc-14'
 assert sha(b/'.config')=='4d5b21a868785abf80ade9eaa3ae54cd3db321ed98de7f2f12efdc0892302711'
 assert sha(cc)=='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'
 m=json.loads((src/'atlas16-r12-lw-control-manifest.json').read_text())
 assert m['parent_manifest_sha256']==PARENT and m['base_pins']==PINS and m['source_only'] and not m['operator_setup_qualified']
 for n,h in m['outputs'].items():assert sha(src/n)==h
 for n,h in PINS.items():assert sha(old/n)==h
 env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
 out.mkdir();results={}
 for n in m['outputs']:
  if not n.endswith('.c'):continue
  stem=Path(n).stem;obj=out/(stem+'.o')
  reference=n if n in PINS else OBS
  ref=Path(reference).stem
  cmd=(b/D/('.'+ref+'.o.cmd')).read_text().splitlines()[0].split(' := ',1)[1]
  args=shlex.split(cmd);assert args[0]==str(cc) and args[-4:-2]==['-c','-o'] and args[-1]==str(old/reference)
  assert not any(x in args for x in (';','&&','||','|','>','<'))
  flags=[x.replace(str(old),str(src)) for x in args[1:-4] if not x.startswith(('-Wp,-MMD,','-DKBUILD_BASENAME='))]
  subprocess.run([str(cc),*flags,'-DCONFIG_ATLAS16_R12_LW_ONE_SHOT=1','-DKBUILD_BASENAME="'+stem+'"','-c','-o',str(obj),str(src/n)],cwd=b,env=env,check=True)
  ud=subprocess.check_output([str(c/'usr/bin/arm-linux-gnueabihf-nm'),'-u',str(obj)],text=True,env=env)
  if n==OBS:
   assert 'atlas_r12_lw_control_once' in ud and 'atlas_gp_kernel_observe' not in ud and 'schedule_timeout_uninterruptible' in ud
  elif stem=='atlas_hps_lw_diag_kernel':
   assert 'fpga_bridge_enable' in ud and 'fpga_bridge_disable' in ud and not any(x in ud for x in ('ioremap','atlas_bridge_owner_step_r8','fpga_mgr_load'))
  else:
   assert not any(x in ud for x in ('fpga_bridge_enable','fpga_bridge_disable','atlas_bridge_owner_step_r8','fpga_mgr_load'))
  results[stem]=sha(obj); print(stem,results[stem])
 (out/'report.json').write_text(json.dumps({'objects':results,'source_only':True,'physical_access_allowed':False},sort_keys=True,indent=2)+'\n')
 print('PASS six ARM source-only R12 LW fixture objects; no runtime operator qualification')
if __name__=='__main__':main()

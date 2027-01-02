#!/usr/bin/env python3
"""Compile the R12 authority adapter only; synthetic challenge, no boot."""
import argparse,hashlib,os,shlex,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser()
 for n in ('build','cross','out'):p.add_argument(n,type=Path)
 a=p.parse_args();b,c,out=(getattr(a,n).resolve() for n in ('build','cross','out'))
 cc=c/'usr/bin/arm-linux-gnueabihf-gcc-14';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 assert sha(b/'.config')=='4d5b21a868785abf80ade9eaa3ae54cd3db321ed98de7f2f12efdc0892302711'
 assert sha(cc)=='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'
 cmd=(b/'drivers/fpga/atlas16/.atlas_r12_aperture_walk.o.cmd').read_text().splitlines()[0].split(' := ',1)[1];args=shlex.split(cmd)
 assert args[0]==str(cc) and args[-4:-2]==['-c','-o'] and not any(x in args for x in (';','&&','||','|','>','<'))
 flags=[x for x in args[1:-4] if not x.startswith(('-Wp,-MMD,','-DKBUILD_BASENAME='))]
 env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
 out.mkdir();base=ROOT/'Software/driver';src=base/'experimental/atlas_r12_lw_control_kernel.c'
 for mode in ('inert','candidate'):
  obj=out/(mode+'.o');extra=[] if mode=='inert' else ['-DCONFIG_ATLAS16_R12_LW_ONE_SHOT=1','-DATLAS_R12_TEST_TOKEN="278A4E6C98B1DF30"']
  subprocess.run([str(cc),'-I'+str(base),'-I'+str(base/'experimental'),*flags,*extra,'-DKBUILD_BASENAME="atlas_r12_lw_control_kernel"','-c','-o',str(obj),str(src)],cwd=b,env=env,check=True)
  und=subprocess.check_output([str(c/'usr/bin/arm-linux-gnueabihf-nm'),'-u',str(obj)],env=env,text=True)
  assert not any(x in und for x in ('fpga_bridge_enable','fpga_bridge_disable','ioremap','atlas_bridge_owner_step_r8','fpga_mgr_load'))
  if mode=='candidate':
   for s in ('atlas_lw_diag_kernel_once','atlas_r12_aperture_walk','atlas_r12_map_guard_clean','atlas_r12_etr_observe_scope','atlas_r10_reset_readback','atlas_socfpga_witness','atlas_r12_boot_receipt_validate','atlas_r12_lw_begin','atlas_r12_lw_facts'):
    assert s in und,s
  else:assert 'atlas_lw_diag_kernel_once' not in und
  print(mode,sha(obj))
 print('PASS real ARM authority adapter and inert default, no direct bridge effects or mapping')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Cross-check R12 independent LW authority evidence on native x86 and emulated A9."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--cross',required=True,type=Path);p.add_argument('--qemu',required=True,type=Path);a=p.parse_args()
 c=a.cross.resolve();q=a.qemu.resolve()
 cc=c/'usr/bin/arm-linux-gnueabihf-gcc-14';ld=c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3';lib=c/'usr/arm-linux-gnueabihf/lib/libc.so.6'
 for f,h in {q:'94f4d938a299230026c759b348a5c8f8eaf05969ee5d7a6819598de8c6d342bb',cc:'c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8',ld:'ca2b396825098cf0997921b8f8e89529b662b4814e5619c95c689c93e35b7fa9',lib:'2f6370faf28af181c727b3817c475888ed108714e57c0076f71081fe3de13e34'}.items():
  assert hashlib.sha256(f.read_bytes()).hexdigest()==h
 env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
 base=ROOT/'Software/driver/experimental';src=base/'atlas_r12_lw_authority.c';original=src.read_text()
 args=['-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base),'-I'+str(base.parent),str(ROOT/'Tools/test_atlas_r12_lw_authority.c'),str(base/'atlas_r12_boot_receipt.c')]
 arm=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','--sysroot='+str(c)]
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);results=[]
  for name,compiler,extra,run in [('host','gcc',[],[]),('arm',str(cc),arm,[str(q),'-cpu','cortex-a9','-L','/',str(ld),'--library-path',str(lib.parent)])]:
   exe=d/name;subprocess.run([compiler,*args,*extra,str(src),'-o',str(exe)],env=env,check=True)
   r=subprocess.run([*run,str(exe)],env=env,check=True,capture_output=True);results.append(r.stdout)
  assert results[0]==results[1];print(results[0].decode().strip(),hashlib.sha256(results[0]).hexdigest())
  for old,new in [('e->mapping_guard_clean==1&&',''),('e->active_table_walk_clean==1&&',''),('e->operator_cold_cycle==1&&',''),('e->operator_dap_disconnected==1&&',''),('e->etr_idle==1&&',''),('e->fault_hold_prepared==1','1'),('||e->owner_and_lease_held!=1',''),('&&e->scope!=AB_R8_LW_ONLY_BITS',''),('s->lost=1;return 0;','return 0;')]:
   if old=='&&e->scope!=AB_R8_LW_ONLY_BITS':
    # Instead weaken scope to admit every nonisolated value.
    old='(e->scope!=AB_R8_ISOLATED_BITS&&e->scope!=AB_R8_LW_ONLY_BITS)';new='0'
   if old=='s->lost=1;return 0;':
    old='fail:\n    s->lost=1;return 0;';new='fail:\n    return 0;'
   assert original.count(old)==1,(old,original.count(old));fault=d/'fault.c';fault.write_text(original.replace(old,new))
   exe=d/'mut';subprocess.run(['gcc',*args,str(fault),'-o',str(exe)],env=env,check=True)
   assert subprocess.run([str(exe)],env=env,capture_output=True).returncode!=0,old
  print('PASS nine compiling weakened authority evidence variants rejected')
if __name__=='__main__':main()

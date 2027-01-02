#!/usr/bin/env python3
"""Compile bounded operator interlock with actual R11 U-Boot flags."""
import argparse,hashlib,os,shlex,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser()
 for n in ('build','cross','out'):p.add_argument(n,type=Path)
 a=p.parse_args();b,c,out=(getattr(a,n).resolve() for n in ('build','cross','out'))
 cc=c/'usr/bin/arm-linux-gnueabihf-gcc-14';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 assert sha(b/'.config')=='3e1a32c7e9e05d088597c5aefae21d2c404ddc6d7b2fe25974bcf265ade4408f'
 assert sha(cc)=='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'
 cmd=(b/'common/.main.o.cmd').read_text().splitlines()[0].split(' := ',1)[1];args=shlex.split(cmd)
 assert args[0]=='arm-linux-gnueabihf-gcc-14' and args[-4:-2]==['-c','-o']
 assert not any(x in args for x in (';','&&','||','|','>','<'))
 flags=[x for x in args[1:-4] if not x.startswith(('-Wp,-MD,','-DKBUILD_BASENAME=','-DKBUILD_MODNAME='))]
 env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
 out.mkdir();base=ROOT/'Software/driver/experimental'
 for src in (ROOT/'Software/boot/atlas_r12_operator_uboot.c',base/'atlas_r12_boot_receipt.c'):
  obj=out/(src.stem+'.o')
  subprocess.run([str(cc),'-I'+str(base),*flags,'-DATLAS_R12_TEST_TOKEN="278A4E6C98B1DF30"',
   '-DKBUILD_BASENAME=KBUILD_STR('+src.stem+')','-DKBUILD_MODNAME=KBUILD_STR('+src.stem+')','-c','-o',str(obj),str(src)],cwd=b,env=env,check=True)
  und=subprocess.check_output([str(c/'usr/bin/arm-linux-gnueabihf-nm'),'-u',str(obj)],text=True,env=env)
  if src.name=='atlas_r12_operator_uboot.c':
   for s in ('tstc','getc','get_timer','atlas_r12_token_byte','atlas_r12_boot_receipt_make','fdt_getprop'):
    assert s in und,s
   assert 'fdt_setprop_inplace' in und
   assert not any(x in und for x in ('fpga_load','socfpga_bridges_reset','run_command','fs_write','mmc_write','do_mem'))
  print(src.name,sha(obj))
 print('PASS actual ARM U-Boot bounded input and RAM-only receipt objects; fixture only')
if __name__=='__main__':main()

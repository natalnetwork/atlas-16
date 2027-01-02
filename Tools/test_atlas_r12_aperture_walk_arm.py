#!/usr/bin/env python3
"""Compile real ARM page-table scanner without linking or running it."""
import argparse,hashlib,os,re,shlex,subprocess
from pathlib import Path
from test_atlas_r12_aperture_arm_objects import CONFIG,CC,sha
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser()
 for n in ('source','parent','build','cross','out'):p.add_argument(n,type=Path)
 a=p.parse_args();src,old,build,cross,out=(getattr(a,n).resolve() for n in ('source','parent','build','cross','out'))
 cc=cross/'usr/bin/arm-linux-gnueabihf-gcc-14'
 assert sha(build/'.config')==CONFIG and sha(cc)==CC and not out.exists()
 cmd=(build/'drivers/fpga/atlas16/.atlas_r11_etr_kernel.o.cmd').read_text().splitlines()[0].split(' := ',1)[1]
 args=shlex.split(cmd);assert args[0]==str(cc) and args[-4:-2]==['-c','-o']
 assert not any(x in args for x in (';','&&','||','|','>','<'))
 flags=[x.replace(str(old),str(src)) for x in args[1:-4] if not x.startswith(('-Wp,-MMD,','-DKBUILD_BASENAME='))]
 env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
 out.mkdir();obj=out/'atlas_r12_aperture_walk.o'
 source=ROOT/'Software/driver/experimental/atlas_r12_aperture_walk.c'
 subprocess.run([str(cc),*flags,'-DCONFIG_ATLAS16_R12_APERTURE_GUARD=1','-DKBUILD_BASENAME="atlas_r12_aperture_walk"','-c','-o',str(obj),str(source)],cwd=build,env=env,check=True)
 dis=subprocess.check_output([str(cross/'usr/bin/arm-linux-gnueabihf-objdump'),'-dr',str(obj)],env=env,text=True)
 assert len(re.findall(r'\bmrc\s+15, 0, \w+, cr2, cr0, \{0\}',dis))==2
 assert len(re.findall(r'\bmrc\s+15, 0, \w+, cr2, cr0, \{2\}',dis))==2
 assert not re.search(r'\bmcr\s+15, 0, \w+, cr2, cr0',dis)
 nm=subprocess.check_output([str(cross/'usr/bin/arm-linux-gnueabihf-nm'),'-u',str(obj)],env=env,text=True)
 assert 'atlas_r12_map_guard_clean' in nm and 'init_mm' in nm
 assert not any(x in nm for x in ('ioremap','fpga_bridge_enable','fpga_bridge_disable','atlas_lw_diag_kernel_once'))
 (out/'walk.disasm').write_text(dis)
 print('PASS actual ARM short-descriptor table walker object',sha(obj),'no fabric mapping or bridge reference')
if __name__=='__main__':main()

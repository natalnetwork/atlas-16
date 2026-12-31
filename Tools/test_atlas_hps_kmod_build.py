"""Compile kernel wrapper against explicitly supplied prepared headers.
Always build in a temporary directory; never install, load or open a device.
A successful generic kernel build is not target boot/FPGA qualification.
"""
import argparse,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser();p.add_argument('--headers',type=Path,required=True);p.add_argument('--arch');p.add_argument('--cross-compile');p.add_argument('--cc');p.add_argument('--hostcc');a=p.parse_args()
 h=a.headers.resolve();assert (h/'Makefile').is_file(),h
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for name in ('Makefile','atlas_hps_transport_uapi.h','atlas_hps_transport_core.h','atlas_hps_transport_core.c','atlas_hps_transport_chrdev.h','atlas_hps_transport_chrdev.c','atlas_hps_resource_map.h','atlas_hps_resource_map.c','atlas_hps_resource_kernel.c'):
   shutil.copyfile(ROOT/'Software/driver'/name,d/name)
  cmd=['make','-C',str(h),'M='+str(d)]
  for key,val in (('ARCH',a.arch),('CROSS_COMPILE',a.cross_compile),('CC',a.cc),('HOSTCC',a.hostcc)):
   if val:cmd.append(key+'='+val)
  subprocess.run(cmd+['modules'],check=True)
  mod=d/'atlas16_hps_transport.ko';assert mod.is_file() and mod.stat().st_size>0
  desc=subprocess.check_output(['file',str(mod)],text=True).strip()
  if a.arch=='arm':assert 'ARM' in desc and 'ELF 32-bit' in desc,desc
  print('PASS kernel module build only:',desc)
if __name__=='__main__':main()

"""Compile kernel wrapper against explicitly supplied prepared headers.
Always build in a temporary directory; never install, load or open a device.
A successful generic kernel build is not target boot/FPGA qualification.
"""
import argparse,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser();p.add_argument('--headers',type=Path,required=True);p.add_argument('--arch');p.add_argument('--cross-compile');p.add_argument('--cc');p.add_argument('--hostcc');p.add_argument('--built-in',action='store_true');a=p.parse_args()
 h=a.headers.resolve();assert (h/'Makefile').is_file(),h
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for name in ('Makefile','atlas_hps_transport_uapi.h','atlas_hps_transport_core.h','atlas_hps_transport_core.c','atlas_hps_transport_chrdev.h','atlas_hps_transport_chrdev.c','atlas_hps_resource_map.h','atlas_hps_resource_map.c','atlas_hps_resource_kernel.c','atlas_hps_lifetime_core.h','atlas_hps_lifetime_core.c','atlas_hps_lifetime_kernel.h','atlas_hps_lifetime_kernel.c','Kconfig'):
   shutil.copyfile(ROOT/'Software/driver'/name,d/name)
  if a.built_in:
   # Exercise Kbuild's non-MODULE branch in the isolated copied source
   # tree. This compiles a built-in archive; no kernel is linked/booted.
   f=d/'Makefile';f.write_text(f.read_text().replace('obj-m += atlas16_hps_transport.o','obj-y += atlas16_hps_transport.o'))
  cmd=['make','-C',str(h),'M='+str(d)]
  for key,val in (('ARCH',a.arch),('CROSS_COMPILE',a.cross_compile),('CC',a.cc),('HOSTCC',a.hostcc)):
   if val:cmd.append(key+'='+val)
  if a.built_in:
   subprocess.run(cmd+['built-in.a'],check=True)
   obj=d/'atlas_hps_lifetime_kernel.o'
   assert obj.is_file() and (d/'built-in.a').is_file()
   desc=subprocess.check_output(['file',str(obj)],text=True).strip()
   if a.arch=='arm':assert 'ARM' in desc and 'ELF 32-bit' in desc,desc
   # Ensure the built-in claim path really retained entropy calls;
   # the compile-only module guard returns before these calls.
   symbols=subprocess.check_output(['readelf','-Ws',str(obj)],text=True)
   assert 'get_random_bytes' in symbols and 'rng_is_initialized' in symbols,symbols
   print('PASS built-in object/archive compilation only:',desc)
   return
  subprocess.run(cmd+['modules'],check=True)
  mod=d/'atlas16_hps_transport.ko';assert mod.is_file() and mod.stat().st_size>0
  desc=subprocess.check_output(['file',str(mod)],text=True).strip()
  if a.arch=='arm':assert 'ARM' in desc and 'ELF 32-bit' in desc,desc
  symbols=subprocess.check_output(['readelf','-Ws',str(d/'atlas_hps_lifetime_kernel.o')],text=True)
  assert 'get_random_bytes' not in symbols and 'rng_is_initialized' not in symbols,symbols
  print('PASS kernel module build only (claim inert):',desc)
if __name__=='__main__':main()

"""Compile kernel wrapper against explicitly supplied prepared headers.
Always build in a temporary directory; never install, load or open a device.
A successful generic kernel build is not target boot/FPGA qualification.
"""
import argparse,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser();p.add_argument('--headers',type=Path,required=True);p.add_argument('--arch');p.add_argument('--cross-compile');p.add_argument('--cc');p.add_argument('--hostcc');p.add_argument('--built-in',action='store_true');p.add_argument('--fpga-api',action='store_true');a=p.parse_args()
 h=a.headers.resolve();assert (h/'Makefile').is_file(),h
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for name in ('Makefile','atlas_hps_isolation_boot_observer.c','atlas_hps_transport_uapi.h','atlas_hps_transport_core.h','atlas_hps_transport_core.c','atlas_hps_transport_chrdev.h','atlas_hps_transport_chrdev.c','atlas_hps_resource_map.h','atlas_hps_resource_map.c','atlas_hps_resource_kernel.c','atlas_hps_lifetime_core.h','atlas_hps_lifetime_core.c','atlas_hps_lifetime_kernel.h','atlas_hps_lifetime_kernel.c','atlas_hps_socfpga_image.h','atlas_hps_socfpga_image.c','atlas_hps_image_core.h','atlas_hps_image_core.c','atlas_hps_bridge_readback.c','atlas_hps_bridge_readback.h','atlas_hps_bridge_owner.c','atlas_hps_bridge_owner.h','atlas_hps_r8_bridge_transition.c','atlas_hps_r8_bridge_transition.h','atlas_hps_r8_window_lease.c','atlas_hps_r8_window_lease.h','atlas_hps_r8_window_kernel.c','atlas_hps_r8_window_kernel.h','atlas_hps_continuity_policy.c','atlas_hps_continuity_policy.h','Kconfig'):
   shutil.copyfile(ROOT/'Software/driver'/name,d/name)
  if a.built_in:
   # Exercise Kbuild's non-MODULE branch in the isolated copied source
   # tree. This compiles a built-in archive; no kernel is linked/booted.
   f=d/'Makefile';f.write_text(f.read_text().replace('obj-m += atlas16_hps_transport.o','obj-y += atlas16_hps_transport.o'))
  if a.fpga_api:
   assert a.built_in,'FPGA API path is object compilation only, not modpost'
   f=d/'Makefile';f.write_text(f.read_text()+'\nccflags-y += -DCONFIG_FPGA=1 -DCONFIG_OF=1\n')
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
   if a.fpga_api:
    manager=subprocess.check_output(['readelf','-Ws',str(d/'atlas_hps_socfpga_image.o')],text=True)
    for symbol in ('fpga_mgr_load','fpga_mgr_lock','fpga_mgr_unlock','of_fpga_mgr_get'):
     assert symbol in manager,(symbol,manager)
    if (h/'.config').is_file() and 'CONFIG_ATLAS16_SOCFPGA_BRIDGE_READBACK=y' in (h/'.config').read_text():
     owner=subprocess.check_output(['readelf','-Ws',str(d/'atlas_hps_bridge_owner.o')],text=True)
     for symbol in ('fpga_bridge_enable','fpga_bridge_disable','atlas_r8_bridge_begin','atlas_r8_bridge_step','atlas_bridge_owner_begin_r8','atlas_bridge_owner_step_r8'):
      assert symbol in owner,(symbol,owner)
     assert 'ioremap' not in owner and 'platform_driver_register' not in owner
     print('PASS R8 source-only bridge effect adapter retained in ARM object')
     windows=subprocess.check_output(['readelf','-Ws',str(d/'atlas_hps_r8_window_kernel.o')],text=True)
     for symbol in ('__request_region','__release_region','ioremap','iounmap','atlas_r8_window_open','atlas_r8_window_close','atlas_kio_platform_resources_validate_profile'):
      assert symbol in windows,(symbol,windows)
     for symbol in ('platform_driver_register','devm_ioremap_resource','readl','writel'):
      assert symbol not in windows,(symbol,windows)
     print('PASS R8 built-in exact reserve/map adapter retained; no registration or register I/O')
   print('PASS built-in object/archive compilation only:',desc,'actual FPGA API branch' if a.fpga_api else '')
   return
  subprocess.run(cmd+['modules'],check=True)
  mod=d/'atlas16_hps_transport.ko';assert mod.is_file() and mod.stat().st_size>0
  desc=subprocess.check_output(['file',str(mod)],text=True).strip()
  if a.arch=='arm':assert 'ARM' in desc and 'ELF 32-bit' in desc,desc
  symbols=subprocess.check_output(['readelf','-Ws',str(d/'atlas_hps_lifetime_kernel.o')],text=True)
  assert 'get_random_bytes' not in symbols and 'rng_is_initialized' not in symbols,symbols
  print('PASS kernel module build only (claim inert):',desc)
if __name__=='__main__':main()

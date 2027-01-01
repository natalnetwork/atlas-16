#!/usr/bin/env python3
"""Read-only manager observer ARM object checks, no board access."""
import sys,re,subprocess
from pathlib import Path
from prepare_atlas_protected_kernel import verify_config
observer,manager,cfg=map(Path,sys.argv[1:4]);verify_config(cfg.read_text(),True,True,True)
def symbols(p):
 h=subprocess.check_output(['readelf','-h',str(p)],text=True);assert 'ELF32' in h and re.search('Machine:\\s+ARM',h)
 return {l.split()[-1] for l in subprocess.check_output(['readelf','-Ws',str(p)],text=True).splitlines() if len(l.split())>=8}
obs=symbols(observer);assert {'atlas_socfpga_acquire','atlas_socfpga_release','atlas_target_socfpga_manager_readback','atlas_manager_classify','atlas_bridge_owner_snapshot'}<=obs
assert not obs & {'atlas_socfpga_program','fpga_mgr_load','fpga_bridge_enable','fpga_bridge_disable','atlas_kio_chrdev_register','ioremap','writel'}
dis=subprocess.check_output(['arm-linux-gnueabihf-objdump','-dr','--disassemble=atlas_target_socfpga_manager_readback',str(manager)],text=True)
assert '<atlas_target_socfpga_manager_readback>:' in dis
calls=re.findall(r'R_ARM_(?:THM_)?CALL\s+(\w+)',dis)
assert not any(re.search('write|program|reset|ioremap|enable|disable',c) for c in calls),calls
assert re.search(r'ldr\s+r\d+,\s*\[r\d+, #2128\]',dis) or '0x850' in dis,dis
print('PASS linked target ARM manager witness uses exclusive read-only manager/bridge references; GPIO MON read at +0x850')

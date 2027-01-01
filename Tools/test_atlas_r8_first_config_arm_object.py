#!/usr/bin/env python3
"""Inspect actual first-config opt-in ARM object, never executes target code."""
import sys,re,subprocess
from pathlib import Path
from prepare_atlas_protected_kernel import verify_config
p,cfg=map(Path,sys.argv[1:3]);verify_config(cfg.read_text(),True,True,True,True)
h=subprocess.check_output(['readelf','-h',str(p)],text=True);assert 'ELF32' in h and re.search(r'Machine:\s+ARM',h)
s=subprocess.check_output(['readelf','-Ws',str(p)],text=True);syms={l.split()[-1] for l in s.splitlines() if len(l.split())>=8}
assert {'atlas_socfpga_acquire','atlas_socfpga_program','atlas_socfpga_witness','atlas_socfpga_release','request_firmware_direct','release_firmware','first_config_safe','atlas_manager_first_config_cold','atlas_manager_first_config_operating'}<=syms
assert not syms & {'fpga_mgr_load','fpga_bridge_enable','fpga_bridge_disable','atlas_bridge_owner_step_r8','atlas_kio_kernel_claim','atlas_kio_chrdev_register','ioremap','writel','readl'}
dis=subprocess.check_output(['arm-linux-gnueabihf-objdump','-dr','--disassemble=first_config_safe',str(p)],text=True)
assert '<first_config_safe>:' in dis
calls=re.findall(r'R_ARM_(?:THM_)?CALL\s+(\w+)',dis)
assert calls.count('atlas_bridge_owner_snapshot')==2 and calls.count('atlas_target_socfpga_manager_readback')==2
assert not any(re.search(r'program|load|enable|disable|write|map|claim',c) for c in calls),calls
assert p.read_bytes().count(bytes.fromhex('c5508c0d4e682f50925d60dce5970b16089c92f1fb5083915196eb6d378cd330'))==1
print('PASS actual ARM one-shot uses exact pinned manager helper, raw guard twice, no bridge/configure bypass or provider calls')

#!/usr/bin/env python3
"""Inspect actual linked-in ARM raw witness instructions and call targets."""
import re,subprocess,sys
from pathlib import Path
core,hps=map(Path,sys.argv[1:3]);dis=subprocess.check_output(['arm-linux-gnueabihf-objdump','-dr','--disassemble=atlas_socfpga_bridge_reset_readback',str(core)],text=True)
assert 'file format elf32-littlearm' in dis and '<atlas_socfpga_bridge_reset_readback>:' in dis
calls=re.findall(r'R_ARM_(?:THM_)?CALL\s+(\w+)',dis)
assert calls.count('reset_control_status')==2
assert set(calls)<={'__gnu_mcount_nc','of_device_is_compatible','of_address_to_resource','of_property_read_variable_u32_array','reset_control_status','_raw_spin_lock_irqsave','_raw_spin_unlock_irqrestore','_printk','__stack_chk_fail'}
assert re.search(r'ldr\s+r\d+,\s*\[r\d+, #12\]',dis) and re.search(r'\bdsb\s+sy\b',dis)
assert re.search(r'\bUND\s+atlas_socfpga_bridge_reset_readback\b',subprocess.check_output(['readelf','-Ws',str(hps)],text=True))
print('PASS actual ARM: scoped raw bank load at +12, two API checks, no reset/write/map calls')

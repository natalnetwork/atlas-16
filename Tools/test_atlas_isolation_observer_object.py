#!/usr/bin/env python3
"""Inspect actual ARM observer object and explicit diagnostic config only."""
from pathlib import Path
import sys,subprocess,re
from prepare_atlas_protected_kernel import verify_config
obj,cfg=map(Path,sys.argv[1:3]);assert verify_config(cfg.read_text(),True,True)['physical_access_allowed'] is False
header=subprocess.check_output(['readelf','-h',str(obj)],text=True);assert 'ELF32' in header and re.search(r'Machine:\s+ARM\b',header)
syms=subprocess.check_output(['readelf','-Ws',str(obj)],text=True);names={l.split()[-1] for l in syms.splitlines() if len(l.split())>=8}
for s in ('atlas_bridge_owner_acquire','atlas_bridge_owner_snapshot','atlas_bridge_owner_release','atlas_r8_bridge_scope','kthread_create_on_node','atlas_isolation_boot_observer'):assert s in names,s
for s in ('fpga_bridge_enable','fpga_bridge_disable','atlas_bridge_owner_step_r8','atlas_bridge_owner_begin_r8','atlas_r8_window_kernel_open','atlas_kio_chrdev_register','fpga_mgr_load','ioremap','writel','readl'):assert s not in names,s
b=obj.read_bytes();assert b'no provider admission' in b and b'handoff_probe=' in b
print('PASS actual opt-in ARM observer object: exact read-only owner APIs, no bridge/config/fabric access symbols')

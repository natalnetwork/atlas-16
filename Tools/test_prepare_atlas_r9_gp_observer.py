#!/usr/bin/env python3
"""Source transformation only: R9 exact pin and one GP call after first configuration."""
from pathlib import Path
from prepare_atlas_r9_gp_observer import patch_observer,patch_kconfig,patch_makefile,OLD_RBF
R=Path(__file__).resolve().parents[1]/'Software/driver'; src=(R/'atlas_hps_isolation_boot_observer.c').read_bytes(); pin='12'*32; size=3141592
out=patch_observer(src,size,pin); assert out.count(b'atlas_gp_kernel_observe(owner,&lease,&gp)')==1 and b'if(!rc)' in out and b'CONFIG_ATLAS16_ISOLATED_GP_OBSERVER' in out; assert out.count(b'3141592')==2 and out.count((','.join('0x%02x'%b for b in bytes.fromhex(pin))).encode())==1 # bytes occur in one array
assert b'atlas16-r9-gp.rbf' in out and b'atlas16-r8-seed3.rbf' not in out
assert b'fpga_bridge_enable(' not in out and b'ioremap(' not in out
for data,n,h in ((src,size,OLD_RBF),(src,0,pin),(src,size,'00'*32),(src+b'\n',size,pin),(out,size,pin)):
 try:patch_observer(data,n,h)
 except ValueError:pass
 else:raise AssertionError('invalid source/pin accepted')
k=patch_kconfig((R/'Kconfig').read_bytes());m=patch_makefile((R/'Makefile').read_bytes());assert b'depends on ATLAS16_ISOLATED_FIRST_CONFIG' in k and b'default n' in k and b'CONFIG_ATLAS16_ISOLATED_GP_OBSERVER) += atlas_hps_gp_observer.o atlas_hps_gp_observer_kernel.o' in m
print('PASS exact R9 observer source transformation; 5 invalid pins/sources refused')

#!/usr/bin/env python3
"""Verify GP helper is anchored to exact already-reviewed manager source."""
import sys,hashlib
from pathlib import Path
from patch_atlas_gp_target import make_patch,OLD_PIN
b=Path(sys.argv[1]).read_bytes();assert hashlib.sha256(b).hexdigest()==OLD_PIN
p=make_patch(b);assert p.count(b'0x10u')==1 and p.count(b'0x14u')==1
assert p.count(b'int atlas_target_gp_write_gpo(')==1 and b'CONFIG_ATLAS16_ISOLATED_GP_OBSERVER' in p
for v in (p,b.replace(b'socfpga_fpga_readl',b'wrong_readl',1),b+b'\n'):
 try:make_patch(v)
 except ValueError:pass
 else:raise AssertionError('changed manager source admitted')
print('PASS exact GP-only target patch, 3 refusals')

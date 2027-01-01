#!/usr/bin/env python3
"""Expected observer rows and adversarial UART variants, not hardware evidence."""
from test_review_atlas_r8_isolated_uart import LOG
from review_atlas_r8_observer_uart import review
ROWS='''[    2.500000] Atlas16 isolated kernel bridge role=1 flags=00000003 reset=1 remap_mask=00000010 remap_shadow=00000000 handoff_probe=00000000 handoff_now=00000000 ports=00000000
[    2.500001] Atlas16 isolated kernel bridge role=2 flags=00000003 reset=1 remap_mask=00000008 remap_shadow=00000000 handoff_probe=00000000 handoff_now=00000000 ports=00000000
[    2.500002] Atlas16 isolated kernel bridge role=3 flags=00000001 reset=1 remap_mask=00000000 remap_shadow=00000000 handoff_probe=00000000 handoff_now=00000000 ports=00000000
[    2.500003] Atlas16 isolated kernel bridge role=4 flags=0000000c reset=0 remap_mask=00000000 remap_shadow=00000000 handoff_probe=000001ff handoff_now=000001ff ports=00000000
[    2.500004] Atlas16 isolated kernel observation result=0 scope=2; no provider admission
'''
MARK='Atlas16 isolation-only userspace; no device admission.'
GOOD=LOG.replace(MARK,ROWS+MARK)
assert review(GOOD)['kernel_isolation_observed']
assert not review(GOOD)['provider_qualified']
assert review(GOOD.replace('flags=00000003','flags=00000001'))['kernel_isolation_observed']
for bad in [LOG,GOOD.replace('role=2','role=1'),GOOD.replace('reset=1','reset=0',1),GOOD.replace('ports=00000000\n[    2.500004]','ports=00000001\n[    2.500004]'),GOOD.replace('handoff_now=000001ff','handoff_now=000003ff'),GOOD.replace('remap_shadow=00000000','remap_shadow=00000010',1),GOOD.replace('scope=2','scope=4'),GOOD.replace('result=0','result=-5'),GOOD.replace(ROWS,ROWS+ROWS),GOOD.replace(ROWS+MARK,MARK+'\n'+ROWS),GOOD.replace(MARK,'Atlas16 isolated kernel observer timed out; no provider admission\n'+MARK),GOOD.replace('Starting kernel ...','Starting kernel ...\nKernel panic')]:
 assert not review(bad)['kernel_isolation_observed'],bad
print('PASS two valid, twelve refused observer UART variants')

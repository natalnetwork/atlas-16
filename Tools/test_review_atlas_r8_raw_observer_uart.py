#!/usr/bin/env python3
"""Independent raw-register evidence required for R7, no authority."""
from test_review_atlas_r8_observer_uart import GOOD,ROWS
from review_atlas_r8_observer_uart import review
RAW=''.join(f'[    2.499999] Atlas16 raw bridge reset id={i} reg=00000007 bit=1 api=0\n' for i in [97,96,98]*2)
S=GOOD.replace(ROWS,RAW+ROWS)
assert review(S,require_raw=True)['kernel_isolation_observed']
for bad in (GOOD,S.replace('reg=00000007','reg=00000003',1),S.replace('bit=1','bit=0',1),S.replace('api=0','api=1',1),S.replace('id=96','id=97',1),S.replace(RAW,RAW+RAW),S.replace(RAW+ROWS,ROWS+RAW),S.replace('id=97 reg','id=100 reg',1)):
 assert not review(bad,require_raw=True)['kernel_isolation_observed']
print('PASS raw six exact ordered samples; eight refusals')

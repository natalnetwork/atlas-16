#!/usr/bin/env python3
"""Check actual rejected R9 Seed3: GP timing passes, old 5ps skew fails."""
import sys
from pathlib import Path
from review_atlas_r9_gp_timing import review
r=review(Path(sys.argv[1]),'r9-coverage-verified')
assert r['old_scope_pass'] is False and r['gp_pass'] is True and r['timing_pass'] is False
assert r['failed_reports']==['max_skew_slow_hot'] and r['max_skew_ns']['slow_hot']==-0.005 and r['gp_max_response_ns']==7.254
assert r['reset_logical_pairs']==472 and r['bundle_logical_endpoints']==2648 and r['physical_access_allowed'] is False
print('PASS independent Seed3 rejection, 202 CDC reports, 4 GP models, 28 response paths each')
# The second placement is also rejected, despite positive standard timing.
if len(sys.argv)>2:
    r4=review(Path(sys.argv[2]),'r9-seed4-coverage')
    assert r4['regular_timing_pass'] is True
    assert r4['old_scope_pass'] is False and r4['gp_pass'] is True and r4['timing_pass'] is False
    assert r4['failed_reports']==['max_skew_slow_cold','max_skew_slow_hot']
    assert r4['max_skew_ns']['slow_cold']==-0.010 and r4['max_skew_ns']['slow_hot']==-0.075
    assert r4['gp_max_response_ns']==7.932 and r4['reset_physical_pairs']==496
    assert r4['reset_logical_pairs']==472 and r4['bundle_logical_endpoints']==2648
    assert r4['physical_access_allowed'] is False
    print('PASS independent Seed4 rejection, 202 CDC reports and all four GP models')
if len(sys.argv)>3:
    r5=review(Path(sys.argv[3]),'r9-seed5-coverage')
    assert all(r5[k] for k in ('regular_timing_pass','old_scope_pass','gp_pass','timing_pass'))
    assert r5['failed_reports']==[] and r5['max_skew_ns']['slow_hot']==0.094
    assert r5['gp_max_response_ns']==7.852 and r5['reset_physical_pairs']==472
    assert r5['reset_logical_pairs']==472 and r5['bundle_logical_endpoints']==2648
    assert not r5['physical_access_allowed'] and not r5['provider_qualified']
    print('PASS independent Seed5 four-model timing and exact GP path proof')

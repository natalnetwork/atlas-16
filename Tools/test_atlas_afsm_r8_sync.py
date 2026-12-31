#!/usr/bin/env python3
"""Reject corrupted extracted review values and uncorrected real R7 evidence."""
import argparse,copy
from pathlib import Path
from review_atlas_afsm_r8_sync import validate,run
from review_atlas_afsm_timing_fix import review,get_rows
from review_atlas_afsm_cdc_details import details
p=argparse.ArgumentParser()
for n in ('fit','kit','cdc'):p.add_argument(n,type=Path)
a=p.parse_args();f=review(a.fit,a.kit);c=details(a.fit,a.kit,a.cdc);r=get_rows(a.fit)
assert run(a.fit,a.kit,a.cdc)['verified_fpga_specified_chains']==7
mutations=[('negative timing',lambda f,c,r:f.update(reported_timing_nonnegative=False)),('missing corner',lambda f,c,r:c['corners'].pop('fast_cold')),('automatic instead of explicit',lambda f,c,r:c['corners']['slow_hot']['chains'][0].update({'Method of Synchronizer Identification':'Automatic'})),('missing MTBF',lambda f,c,r:c['corners']['slow_hot']['chains'][0].update({'Worst-Case MTBF (years)':'Not Calculated'})),('wrong chain',lambda f,c,r:c['corners']['slow_hot']['chains'][0]['registers'].pop()),('extra input',lambda f,c,r:c['paths']['input']['fpga_paths'].append(['KEY[0]','unqualified','sys_clk'])),('ignored assignment',lambda f,c,r:r.update({'atlas_afsm_map.fit.rpt':b'Critical Warning (136021): Ignored assignment ANALYZE_METASTABILITY'}))]
for name,mutate in mutations:
    ff,cc,rr=copy.deepcopy(f),copy.deepcopy(c),dict(r);mutate(ff,cc,rr)
    try:validate(ff,cc,rr)
    except ValueError:print('PASS reject '+name)
    else:raise AssertionError('accepted '+name)
print('PASS exact R8 7 specified chains at all 4 corners; 7 corrupted checks rejected')

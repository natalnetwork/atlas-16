#!/usr/bin/env python3
"""Actual R4 UCP inventory and malformed report refusals."""
import argparse
from pathlib import Path
from review_atlas_document_v4_timing import read_archive
try: from review_atlas_document_v4_unconstrained import parse, review
except ImportError as e:raise AssertionError('missing exact UCP inventory auditor') from e

def reject(fn):
 try:fn()
 except ValueError:return
 raise AssertionError('bad UCP admitted')

def main():
 p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('kit',type=Path);a=p.parse_args()
 r=review(a.archive,a.kit);assert r['setup']['input_path_count']==r['hold']['input_path_count']==22361
 assert r['setup']['input_path_sources']['KEY[0]']==22232 and r['hold']['input_path_sources']['KEY[0]']==22232
 assert r['setup']['output_path_count']==r['hold']['output_path_count']==327
 assert r['setup']['input_port_count']==35 and r['setup']['output_port_count']==39
 assert r['unconstrained_clock_targets']==['HPS_I2C0_SCLK','HPS_I2C1_SCLK','HPS_USB_CLKOUT']
 assert r['setup']['key0_path_fraction']>0.994 and not r['physical_access_allowed']
 b=read_archive(a.archive)['unconstrained.rpt'];s=b.decode()
 reject(lambda:parse(s.replace('22361','22362',1)))
 reject(lambda:parse(s.replace('; Hold Analysis ;','; Setup Analysis ;',1)))
 # Remove an actual path row, leaving summary untouched.
 ls=s.splitlines();i=next(i for i,l in enumerate(ls) if l.startswith('; KEY[0]') and 'sys_clk' in l);reject(lambda:parse('\n'.join(ls[:i]+ls[i+1:])))
 # Add a duplicate path row without changing its count summary.
 reject(lambda:parse('\n'.join(ls[:i]+[ls[i]]+ls[i:])))
 print('PASS actual R4 22,361/327 UCP paths per analysis, 22,232 KEY0 paths, four malformed refusals')
if __name__=='__main__':main()

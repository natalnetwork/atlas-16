#!/usr/bin/env python3
"""Actual R7/R8 coverage scope identity and R8 I/O inventory."""
import sys
from pathlib import Path
from atlas_document45_r8_scope import compare_scope,inspect
from review_atlas_document45_r7_coverage import archive

def main(r7fit,r7kit,r7details,r7cover,r8fit,r8kit,r8details,r8cover):
    r=inspect(r7fit,r7kit,r7details,r7cover,r8fit,r8kit,r8details,r8cover)
    assert r['reset_raw_r7']==480 and r['reset_raw_r8']==472
    assert r['reset_logical_pairs']==472 and r['bundle_logical_endpoints']==2648
    assert r['fpga_io']['unconstrained']['output_paths']['fpga']==225
    assert all(x['calculated_controls']==26 for x in r['fpga_io']['mtbf'].values())
    assert not r['physical_access_allowed']
    a=archive(r7details);b=archive(r8details)
    def reject(name,old,new):
        assert old in b[name]
        try:compare_scope(a,{**b,name:b[name].replace(old,new,1)})
        except ValueError:return
        raise AssertionError('accepted changed logical scope '+name)
    reject('constraint_endpoints.tsv',b'bundle\t0\tsource\t',b'bundle\t1\tsource\t')
    reject('reset_path_pairs.tsv',b'\tsys\tremoval\t',b'\tsys\tsetup\t')
    print('PASS actual R8 unchanged logical scope, two endpoint mutations refused')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))

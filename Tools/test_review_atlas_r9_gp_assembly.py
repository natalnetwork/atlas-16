#!/usr/bin/env python3
"""Replay actual accepted evidence; reject independently corrupted inputs."""
import sys,tempfile
from pathlib import Path
from review_atlas_r9_gp_assembly import bind,RBF_SHA,sha
paths=[Path(x) for x in sys.argv[1:]]
assert len(paths)==5
e,rbf=bind(*paths)
assert e['timing_pass'] and e['qts_matches_r8'] and e['handoff_files']==15
assert e['rbf_sha256']==sha(rbf)==RBF_SHA and not e['physical_access_allowed']
with tempfile.TemporaryDirectory() as t:
    for i in range(3):
        data=paths[i].read_bytes();p=Path(t)/paths[i].name;p.write_bytes(data[:-1]+bytes([data[-1]^1]));args=paths.copy();args[i]=p
        try:bind(*args)
        except ValueError:pass
        else:raise AssertionError('mutated evidence accepted')
print('PASS exact Seed5 timing/assembly and R8 QTS binding; 3 mutated archives refused')

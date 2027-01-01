#!/usr/bin/env python3
"""Source-integrity and exact generated Qsys GP port binding tests."""
import sys
from pathlib import Path
from prepare_atlas_r9_gp import inspect_r8
from atlas_r9_gp_binding import review_generated,patch_shell,patch_qsf
rows=inspect_r8(Path(sys.argv[1])); review=review_generated(rows,Path(sys.argv[2]));assert review['connections']==304 and review['old_leaf_unchanged']>=109
p='rtl/atlas_file_document_continuity_board_top.sv'; out=patch_shell(rows[p]); assert out.count(b'atlas_gp_witness gp_witness(')==1 and out.count(b'.hps_0_h2f_gp_gp_in(atlas_gp_in)')==1 and out.count(b'.hps_0_h2f_gp_gp_out(atlas_gp_out)')==1; assert b'assign gp_flags[23]' not in out
assert all(out.count(('assign gp_flags[%d]'%i).encode())==1 for i in range(23))
q=patch_qsf(rows['atlas_document45_hid.qsf']); assert q.startswith(rows['atlas_document45_hid.qsf']) and b'NUM_PARALLEL_PROCESSORS 4' in q and q.count(b'rtl/atlas_gp_witness.sv')==1
for f,x in ((patch_shell,out),(patch_qsf,q),(patch_shell,rows[p].replace(b'wire file_actual_cpu_reset;',b'wire other;'))):
 try:f(x)
 except ValueError:pass
 else:raise AssertionError('duplicate or changed source accepted')
print('PASS exact Qsys 304 identical connections, 23 status bits, original R8 unchanged; 3 refusals')

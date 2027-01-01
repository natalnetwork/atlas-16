#!/usr/bin/env python3
"""Validate exact R8 archive preflight and GP-only Qsys modification."""
import hashlib,sys,tempfile,zipfile
from pathlib import Path
from prepare_atlas_r9_gp import inspect_r8,patch_qsys
archive=Path(sys.argv[1]); rows=inspect_r8(archive)
assert len(rows)==250
name='qsys/atlas_file_document_hps.qsys'; prev=rows[name]; updated=patch_qsys(prev)
assert b'<parameter name="GP_Enable" value="true" />' in updated
assert b'internal="hps_0.h2f_gp"' in updated
assert updated.replace(b'<parameter name="GP_Enable" value="true" />',b'<parameter name="GP_Enable" value="false" />').replace(b' <interface name="hps_0_h2f_gp" internal="hps_0.h2f_gp" type="conduit" dir="end" />\n',b'')==prev
for bad in (updated,prev.replace(b'GP_Enable',b'NO_GP'),prev.replace(b'hps_0.f2h_stm_hw_events',b'changed')):
 try:patch_qsys(bad)
 except ValueError:pass
 else:raise AssertionError('unexpected Qsys accepted')
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'mutated.zip'; raw=bytearray(archive.read_bytes());raw[-32]^=1;p.write_bytes(raw)
 try: inspect_r8(p)
 except ValueError:pass
 else:raise AssertionError('mutated archive accepted')
print('PASS exact 250 R8 files, only GP conduit/parameter, four refusals')

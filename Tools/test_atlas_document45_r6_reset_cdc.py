#!/usr/bin/env python3
"""R6 exact reset-cut test from real R5 fitted register inventory; not STA."""
import sys, subprocess, tempfile
from pathlib import Path
import test_atlas_document45_cdc_constraints as base
p=Path(sys.argv[1])
data=p.read_bytes()
base.archive_rows=lambda unused:{'register_inventory.tsv':data}
inventory=base.rows(p)
for n in inventory:
 if "|atlas_sprite_cache:cache|captured_" in n:inventory[n]="P"
prefix1='atlas_file_document_hps:hps_sys|atlas_hps_avalon_agent_pointer:extended_mailbox|atlas_hps_avalon_agent:implementation|saved_data[6]'
prefix2='atlas_pixel_pll_guard:native_pixel.qualify|lock_sync[1]'
for n in data.decode().splitlines()[1:]:
 name=n.split('\t')[0]
 if name.startswith((prefix1,prefix2)):inventory[name]='S'
assert all(any(n.startswith(prefix) for n in inventory) for prefix in (prefix1,prefix2))
# Actual fitted inventory includes all original and duplicated registers;
# fixture proves both sources stay source-clock scoped and only hit their
# async assertion pipe, never downstream pixel state.
stub=base.STUB.replace('global cuts;assert_pair $args;incr cuts','''global cuts;assert_pair $args;incr cuts
 foreach x [lindex $args 1] {
  foreach y [lindex $args 3] {
   if {[string match {*|saved_data*} $x] && ![string match {*|external_720p.reset_pipe*} $y]} {error "wrong saved_data reset target"}
   if {[string match {*|lock_sync*} $x] && ![string match {*|pixel_reset_pipe*} $y]} {error "wrong lock reset target"}
  }
 }
''')
with tempfile.TemporaryDirectory() as td:
 d=Path(td); (d/'fixture.tcl').write_text(stub)
 sdc=base.ROOT/'Hardware/experimental/atlas_document45_cdc_r6.tcl'
 if not sdc.exists():sdc=base.TCL
 def run(iv):
  (d/'inv').write_text(''.join(n+'\t'+c+'\n' for n,c in iv.items()))
  return subprocess.run(['tclsh',str(d/'fixture.tcl'),str(d/'inv'),str(sdc),'direct'],capture_output=True,text=True,timeout=60)
 r=run(inventory)
 assert r.returncode==0 and 'PASS cuts=30 max=9 min=9 skew=9' in r.stdout,r.stdout+r.stderr
 print(r.stdout.strip())
 for prefix in (prefix1,prefix2):
  for mode in ('wrong clock','missing'):
   iv=dict(inventory)
   for n in list(iv):
    if n.startswith(prefix):
     if mode=='missing': del iv[n]
     else:iv[n]='P'
   r=run(iv)
   assert r.returncode!=0 and 'cuts=0 bundles=0' in r.stdout,r.stdout+r.stderr
 print('PASS four reset source mutations rejected before any exception applied')

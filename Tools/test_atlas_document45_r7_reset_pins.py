#!/usr/bin/env python3
"""Read R5 register inventory, exercise R7 exact async-clear pin proof.
This is a Tcl fixture; the actual R6 vendor experiment is a separate gate.
"""
import sys,subprocess,tempfile
from pathlib import Path
import test_atlas_document45_cdc_constraints as base
data=Path(sys.argv[1]).read_bytes()
base.archive_rows=lambda unused:{'register_inventory.tsv':data}
inventory=base.rows(Path(sys.argv[1]))
for line in data.decode().splitlines()[1:]:
 n=line.split('\t')[0]
 if '|saved_data[6]' in n or 'atlas_pixel_pll_guard:native_pixel.qualify|lock_sync[1]' in n:inventory[n]='S'
for n in inventory:
 if '|atlas_sprite_cache:cache|captured_' in n:inventory[n]='P'
# Always require exact four conditioner registers in the fixture.
targets=[f'{p}[{i}]' for p in ('atlas16_top:core|external_720p.reset_pipe','atlas_native720_hdmi_out:native_output.output_bank|pixel_reset_pipe') for i in (0,1)]
assert all(inventory[n]=='P' for n in targets)
stub=base.STUB.replace('set variant [lindex $argv 2]','set variant direct; set resetfault [lindex $argv 2]; set pins 0')
stub=stub.replace('if {$opt eq "-name"} {return $reg}','''if {$opt eq "-name"} {return $reg}
 if {$opt eq "-asynch_edges"} {
    global resetfault
    if {$resetfault eq "missing_edge"} {return {}}
    if {$resetfault eq "duplicate_edge"} {return [list "async:$reg" extra]}
    return [list "async:$reg"]
 }''')
stub=stub.replace('set edge [lindex $edge 0]','''set edge [lindex $edge 0]
 if {[string first "async:" $edge]==0} {return "clear:[string range $edge 6 end]"}''')
stub=stub.replace('proc get_clocks {filter} {return {S P}}','''proc get_clocks {filter} {if {$filter eq "*"} {return {S P}};return $filter}
proc get_pin_info {opt pin} {
 global resetfault
 if {$opt eq "-suffix"} {return [expr {$resetfault eq "wrong_suffix"?"d":"clrn"}]}
 if {$opt eq "-name"} {return "[string range $pin 6 end]|clrn"}
 error "bad pin info"
}
proc get_pins args {
 global resetfault
 set n [lindex [lindex $args end] 0]
 if {$resetfault eq "missing_pin"} {return {}}
 if {$resetfault eq "wrong_identity"} {return wrong}
 return [list "clear:[string range $n 0 end-5]"]
}''')
stub=stub.replace('global cuts;assert_pair $args;incr cuts',r'''global cuts pins;incr cuts
 if {[lindex $args 0] eq "-setup"} {
   if {[llength $args]!=5 || [lindex $args 1] ne "-from" || [lindex $args 2] ne "S" || [lindex $args 3] ne "-to"} {error "wrong reset cut"}
   if {![regexp {^clear:(atlas16_top:core[|]external_720p[.]reset_pipe|atlas_native720_hdmi_out:native_output[.]output_bank[|]pixel_reset_pipe)\[[01]\]$} [lindex [lindex $args 4] 0]]} {error "non-conditioner reset pin"}
   incr pins;return
 }
 assert_pair $args''')
stub=stub.replace('puts "PASS cuts=$cuts max=$maxs min=$mins skew=$skews"','puts "PASS cuts=$cuts pins=$pins max=$maxs min=$mins skew=$skews"')
with tempfile.TemporaryDirectory() as td:
 d=Path(td);(d/'fixture.tcl').write_text(stub)
 sdc=base.ROOT/'Hardware/experimental/atlas_document45_cdc_r7.tcl'
 if not sdc.exists():sdc=base.ROOT/'Hardware/experimental/atlas_document45_cdc_r6.tcl'
 def run(iv,fault):
  (d/'inv').write_text(''.join(n+'\t'+c+'\n' for n,c in iv.items()))
  return subprocess.run(['tclsh',str(d/'fixture.tcl'),str(d/'inv'),str(sdc),fault],capture_output=True,text=True)
 r=run(inventory,'direct')
 assert r.returncode==0 and 'PASS cuts=30 pins=4 max=9 min=9 skew=9' in r.stdout,r.stdout+r.stderr
 print(r.stdout.strip())
 for f in ('missing_edge','duplicate_edge','wrong_suffix','missing_pin','wrong_identity'):
  r=run(inventory,f);assert r.returncode!=0 and 'cuts=0 bundles=0' in r.stdout,(f,r.stdout,r.stderr)
 iv=dict(inventory);iv[targets[0]]='S';r=run(iv,'direct');assert r.returncode!=0 and 'cuts=0 bundles=0' in r.stdout
 print('PASS six missing/wrong async reset edge/pin/clock mutations rejected before any exception')

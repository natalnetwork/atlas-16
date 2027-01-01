#!/usr/bin/env python3
"""Exercise the actual coverage Tcl via stubs; no Quartus proof."""
import subprocess,tempfile
from pathlib import Path
from package_atlas_document45_r5_coverage import tcl
from test_atlas_document_v4_timing_paths import SCRIPT
def main(tcl_factory=tcl,groups=28):
 stub=SCRIPT.replace('set quartus(args) [list [lindex $argv 0]]','set quartus(args) [list [lindex $argv 0] {system_pll|PLL_OUTPUT_COUNTER|divclk} {native_pixel|PLL_OUTPUT_COUNTER|divclk}]')
 stub=stub.replace('proc read_sdc args {}','''proc read_sdc args {
 global atlas_d45_cuts atlas_d45_bundles fault atlas_d45_strict_clock atlas_d45_clock_deferred atlas_d45_clock_paths
 if {!$atlas_d45_strict_clock} {error "strict mode not set"}
 set atlas_d45_clock_deferred {}
 if {$fault==3} {dict set atlas_d45_clock_deferred bad missing}
 set atlas_d45_clock_paths {}
 set atlas_d45_cuts {};set atlas_d45_bundles {}
 set num [expr {$fault==2?27:28}]
 for {set i 0} {$i<$num} {incr i} {lappend atlas_d45_cuts [list [list a] [list b]]}
 for {set i 0} {$i<9} {incr i} {lappend atlas_d45_bundles [list [list a] [list b] 13.469]}
}''').replace('27:28',f'{groups-1}:{groups}')
 stub=stub.replace('proc get_registers args', '''proc get_clocks {pattern} {return [list {system_pll|PLL_OUTPUT_COUNTER|divclk} {native_pixel|PLL_OUTPUT_COUNTER|divclk}]}
proc get_collection_size {c} {llength $c}
proc get_clock_info {opt c} {return $c}
proc report_exceptions args {foreach flag {-valid -ignored -detail} {if {[lsearch -exact $args $flag]>=0} {error "unsupported switch $flag"}};make_file $args}
proc report_sdc args {make_file $args}
proc report_clocks args {make_file $args}
proc report_max_skew args {make_file $args}
proc get_registers args''').replace('*guard_recovery_slow_cold*','*bundle_3_setup_slow_hot*')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);t=d/'coverage.tcl';t.write_text(tcl_factory());f=d/'stub.tcl';f.write_text(stub)
  for fault in (0,1,2,3):
   dest=d/str(fault);dest.mkdir();r=subprocess.run(['tclsh',str(f),str(dest),str(fault),str(t)],capture_output=True,text=True)
   assert bool(r.returncode)==bool(fault),(r.stdout,r.stderr)
   if fault==3:
    assert 'strict post-fit clock proof incomplete' in r.stderr;continue
   if fault==2:
    assert 'actual constraint group count differs' in r.stderr;continue
   stat=(dest/'report_status.tsv').read_text()
   assert stat.count('\tOK')==206+2*(groups-28)-fault and stat.count('\tERROR')==fault,stat
   assert len((dest/'constraint_endpoints.tsv').read_text().splitlines())==1+2*(groups+9)
   assert (dest/f'control_{groups-1}_hold_exceptions.rpt').is_file() and (dest/'bundle_8_setup_exceptions.rpt').is_file()
   assert (dest/'same_pix_fast_hot.rpt').is_file() and (dest/'max_skew_slow_hot.rpt').is_file()
 print(f'PASS coverage Tcl: {206+2*(groups-28)} report operations, four corners, {groups}/9 endpoint groups, injected report and missing-group failures')
if __name__=='__main__':main()

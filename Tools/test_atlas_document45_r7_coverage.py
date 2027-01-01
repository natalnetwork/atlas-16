#!/usr/bin/env python3
"""Diagnostic R7 Tcl orchestration: four corners, 26/4/9 groups, pin pairs."""
import subprocess,tempfile
from pathlib import Path
from package_atlas_document45_r7_coverage import tcl
from test_atlas_document_v4_timing_paths import SCRIPT
SYS='system_pll|PLL_OUTPUT_COUNTER|divclk'
PIX='native_pixel|PLL_OUTPUT_COUNTER|divclk'
def main():
 stub=SCRIPT.replace('set quartus(args) [list [lindex $argv 0]]',f'set quartus(args) [list [lindex $argv 0] {{{SYS}}} {{{PIX}}}]')
 stub=stub.replace('proc read_sdc args {}',r'''proc read_sdc args {
 global atlas_d45_cuts atlas_d45_bundles atlas_d45_reset_pins fault atlas_d45_strict_clock atlas_d45_clock_deferred atlas_d45_clock_paths
 if {!$atlas_d45_strict_clock} {error "strict mode not set"}
 set atlas_d45_clock_deferred {}
 if {$fault==3} {dict set atlas_d45_clock_deferred bad missing}
 set atlas_d45_clock_paths {};set atlas_d45_cuts {};set atlas_d45_bundles {};set atlas_d45_reset_pins {}
 for {set i 0} {$i<26} {incr i} {lappend atlas_d45_cuts [list [list a] [list b]]}
 for {set i 0} {$i<9} {incr i} {lappend atlas_d45_bundles [list [list a] [list b] 13.469]}
 for {set i 0} {$i<($fault==2?3:4)} {incr i} {lappend atlas_d45_reset_pins [list {system_pll|PLL_OUTPUT_COUNTER|divclk} [list pin$i] reg$i pin$i]}
}''')
 stub=stub.replace('proc get_registers args {return {a b}}',r'''proc get_registers args {if {[llength $args]} {return [lindex $args end]};return {a b}}
proc get_clocks {pattern} {return [list {system_pll|PLL_OUTPUT_COUNTER|divclk} {native_pixel|PLL_OUTPUT_COUNTER|divclk}]}
proc get_collection_size {c} {llength $c}
proc get_clock_info {opt c} {return $c}
proc report_exceptions args {make_file $args}
proc report_sdc args {make_file $args}
proc report_clocks args {make_file $args}
proc report_max_skew args {make_file $args}
proc get_timing_paths args {
 if {[lsearch -exact $args -pairs_only]<0} {error "pair selection absent"}
 if {[lsearch -exact $args -recovery]>=0 && [lindex $args [expr {[lsearch -exact $args -from_clock]+1}]] eq {system_pll|PLL_OUTPUT_COUNTER|divclk}} {return {}}
 return [list path1]
}
proc get_path_info {opt p} {if {$opt eq "-slack"} {return 1.0};return $opt}
proc get_node_info {opt p} {return $p}
''').replace('*guard_recovery_slow_cold*','*bundle_3_setup_slow_hot*')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'coverage.tcl').write_text(tcl());(d/'stub.tcl').write_text(stub)
  for fault in (0,1,2,3):
   dst=d/str(fault);dst.mkdir();r=subprocess.run(['tclsh',str(d/'stub.tcl'),str(dst),str(fault),str(d/'coverage.tcl')],capture_output=True,text=True)
   assert bool(r.returncode)==bool(fault),(fault,r.stdout,r.stderr)
   if fault==3:
    assert 'strict post-fit clock proof incomplete' in r.stderr;continue
   if fault==2:
    assert 'actual constraint group count differs' in r.stderr;continue
   stat=(dst/'report_status.tsv').read_text();assert stat.count('\tOK')==202-fault and stat.count('\tERROR')==fault
   assert len((dst/'reset_pins.tsv').read_text().splitlines())==5
   # Four corners * (four registers * two domains * four checks + two local checks).
   rows=(dst/'reset_path_pairs.tsv').read_text().splitlines()
   assert len(rows)==1+4*(4*2*4+2)
   assert sum('\tsys\trecovery\t0\t' in x for x in rows)==16
 print('PASS R7 coverage Tcl: 202 reports, 136 reset-pair rows, four corners; missing-group/deferred/report faults rejected')
if __name__=='__main__':main()

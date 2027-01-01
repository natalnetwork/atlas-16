"""Tcl orchestration under stubbed commands; no Quartus result or timing proof."""
import subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=r'''
proc load_package args {}
proc project_open args {}
proc create_timing_netlist args {}
proc read_sdc args {}
proc update_timing_netlist args {}
proc set_operating_conditions args {}
proc delete_timing_netlist args {}
proc project_close args {}
proc get_registers args {return {a b}}
proc foreach_in_collection {v collection body} {upvar 1 $v item;foreach item $collection {uplevel 1 $body}}
proc get_register_info {option reg} {if {$option eq "-type"} {return reg};if {$reg eq "a"} {return "atlas_fpga_continuity_guard:guard|continuity_ok"};return other}
proc report_timing args {global commandlog;puts $commandlog $args;make_file $args}
proc report_ucp args {make_file $args}
proc report_clock_transfers args {make_file $args}
proc report_metastability args {make_file $args}
proc report_min_pulse_width args {make_file $args}
proc make_file {argslist} {global fault;set p [lindex $argslist [expr {[lsearch -exact $argslist -file]+1}]];if {$fault && [string match *guard_recovery_slow_cold* $p]} {error fixture};set f [open $p w];puts $f fixture;close $f}
set quartus(args) [list [lindex $argv 0]]
set fault [lindex $argv 1]
set commandlog [open [file join [lindex $argv 0] commands.log] w]
source [lindex $argv 2]
close $commandlog
'''
def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);fixture=d/'fixture.tcl';fixture.write_text(SCRIPT)
  for fault in (0,1):
   p=d/str(fault);p.mkdir();r=subprocess.run(['tclsh',str(fixture),str(p),str(fault),str(ROOT/'Tools/atlas_document_v4_timing_paths.tcl')],capture_output=True,text=True)
   assert bool(r.returncode)==bool(fault),(r.returncode,r.stdout,r.stderr)
   status=(p/'report_status.tsv').read_text();assert 'guard_registers\t1' in status and 'continuity_marker_registers\t1' in status and status.count('\tERROR')==fault
   assert (p/'guard_removal_fast_hot.rpt').exists() and (p/'pulse_fast_hot.rpt').exists() and (p/'mtbf_fast_hot.rpt').exists(),status
   assert status.count('\tOK')==35-fault,(status.count('\tOK'),fault)
  print('PASS 4 PVT corners, 35 detailed report operations and failure-preserving orchestration')
if __name__=='__main__':main()

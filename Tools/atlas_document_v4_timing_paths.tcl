# Existing fitted document v4 R2 only. Never change constraints or program.
load_package sta
if {[llength $quartus(args)] != 1} {error "expected output directory"}
set dest [file normalize [lindex $quartus(args) 0]]
project_open -revision atlas_document_v4_map atlas_document_v4_map
create_timing_netlist -model slow -voltage 1100 -temperature -40
read_sdc
update_timing_netlist
set status [open [file join $dest report_status.tsv] w]
puts $status "report\tstatus"
set failures 0
proc collect {name command} {
    global status failures
    if {[catch {uplevel 1 $command} message]} {
        incr failures
        puts $status "$name\tERROR"
        puts "ATLAS16 report failed $name : $message"
    } else {puts $status "$name\tOK"}
    flush $status
}
collect unconstrained [list report_ucp -file [file join $dest unconstrained.rpt]]
collect clock_setup [list report_clock_transfers -setup -file [file join $dest clock_setup.rpt]]
collect clock_hold [list report_clock_transfers -hold -file [file join $dest clock_hold.rpt]]
set out [open [file join $dest register_inventory.tsv] w]
puts $out "register\ttype"
set counts [dict create guard 0 retention 0]
foreach_in_collection reg [get_registers] {
    set name [get_register_info -name $reg]
    set stage [get_register_info -type $reg]
    puts $out "$name\t$stage"
    if {[string match *atlas_fpga_continuity_guard* $name]} {dict incr counts guard}
    if {[string match *continuity_ok* $name]} {dict incr counts retention}
}
close $out
puts $status "guard_registers\t[dict get $counts guard]"
puts $status "continuity_marker_registers\t[dict get $counts retention]"
if {[dict get $counts guard] == 0 || [dict get $counts retention] == 0} {
    incr failures
    puts "ATLAS16 fitted continuity endpoints not identified; review actual names"
}
set conditions {slow -40 slow_cold slow 100 slow_hot fast -40 fast_cold fast 100 fast_hot}
foreach {model temp suffix} $conditions {
    set_operating_conditions -model $model -voltage 1100 -temperature $temp
    update_timing_netlist
    puts "ATLAS16 CORNER $model 1100mV ${temp}C"
    collect sys_setup_${suffix} [list report_timing -setup -from_clock sys_clk -to_clock sys_clk -npaths 80 -nworst 1 -detail full_path -file [file join $dest sys_setup_${suffix}.rpt]]
    collect sys_hold_${suffix} [list report_timing -hold -to_clock sys_clk -npaths 40 -nworst 1 -detail full_path -file [file join $dest sys_hold_${suffix}.rpt]]
    collect mtbf_${suffix} [list report_metastability -nchains 2000 -file [file join $dest mtbf_${suffix}.rpt]]
    # Global pulse checks and targeted recovery/removal. These reports do
    # NOT by themselves prove minimum asynchronous raw-loss pulse width.
    collect pulse_${suffix} [list report_min_pulse_width -file [file join $dest pulse_${suffix}.rpt]]
    if {[dict get $counts retention] > 0} {
        set marker [get_registers {*continuity_ok*}]
        foreach kind {setup hold recovery removal} {
            collect guard_${kind}_${suffix} [list report_timing -$kind -to $marker -npaths 50 -nworst 1 -detail full_path -file [file join $dest guard_${kind}_${suffix}.rpt]]
        }
    }
}
close $status
delete_timing_netlist
project_close
puts "ATLAS16 TARGETED REPORTS DONE; errors=$failures"
if {$failures != 0} {error "incomplete targeted timing evidence"}

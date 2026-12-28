# Tcl command/selection fixture only: never a Timing Analyzer.
set mode [lindex $argv 0]
set script [lindex $argv 1]
set prefix {atlas_ne2000_host_cdc_frontend:bridge|}
set t "${prefix}atlas_ne2000_cdc_mailbox:transport|"
set registers {}
foreach {base width} [list ${t}h_launch 183 ${t}d_capture 183 ${t}d_launch 186 ${t}h_capture 186 ${t}request_sync 2 ${t}response_sync 2 ${t}h_up_sync 2 ${t}d_up_sync 2 ${t}h_reset_release 2 ${t}d_reset_release 2 ${prefix}run_sync 2 ${prefix}ack_sync 2 ${prefix}h_control_release 2 ${prefix}d_control_release 2] {
    for {set i 0} {$i<$width} {incr i} {lappend registers [format {%s[%d]} $base $i]}
}
foreach n [list ${t}req_toggle ${t}reply_toggle ${prefix}run_enable ${prefix}ack] {lappend registers $n}
set calls {}
proc get_collection_size {x} {llength $x}
proc get_registers {names} {
    global registers mode
    set r {}
    foreach n $names {
        if {$mode eq "missing" && [string match {*h_launch\[17\]} $n]} continue
        if {$n in $registers} {
            if {$mode eq "wrong_name" && [string match {*request_sync\[0\]} $n]} {lappend r other_register} else {lappend r $n}
            if {$mode eq "duplicate" && [string match {*run_sync\[0\]} $n]} {lappend r "${n}_dup"}
        }
    }
    return $r
}
proc foreach_in_collection {var lst body} {
    upvar 1 $var local
    foreach local $lst {uplevel 1 $body}
}
proc get_register_info {opt n} {if {$opt ne "-name"} {error option};return $n}
proc get_clocks {args} {
    global mode
    if {[llength $args]==2 && [lindex $args 0] eq "-of_objects"} {
        set n [lindex $args 1]
        if {[regexp {\|(h_launch|h_capture|response_sync|d_up_sync|h_reset_release|h_control_release|run_sync)\[} $n] || [regexp {\|(req_toggle|ack)$} $n]} {set c host} else {set c nic}
        if {$mode eq "wrong_clock" && [string match {*d_capture\[89\]} $n]} {set c host}
        if {$mode eq "multi_clock" && [string match {*ack_sync\[1\]} $n]} {return {nic host}}
        return [list $c]
    }
    set n [lindex $args 0]
    if {$mode eq "no_clock" && $n eq "host"} {return {}}
    return [list $n]
}
proc get_clock_info {opt n} {
    global mode
    if {$opt eq "-name"} {return $n}
    if {$opt ne "-period"} {error option}
    if {$mode eq "bad_period" && $n eq "host"} {return 0}
    return [expr {$n eq "host"?13.0:20.0}]
}
foreach cmd {set_false_path set_max_delay set_min_delay set_max_skew} {
    proc $cmd {args} [format {global calls; lappend calls [linsert $args 0 %s]} $cmd]
}
proc expect {b why} {if {![uplevel 1 [list expr $b]]} {error $why}}
source $script
set code [catch {atlas_ne2000_cdc_constraints $prefix host [expr {$mode eq "same_clock"?"host":"nic"}]} msg]
if {$mode ne "good"} {
    expect {$code != 0 && [llength $calls] == 0} "bad selection/budget must fail before timing exceptions: $mode $msg"
    puts "Rejected $mode"
    exit
}
expect {$code == 0} "constraint invocation failed: $msg"
expect {[llength $calls]==12} "expected six targeted false paths and six data constraints"
set false 0; set payload 0
foreach c $calls {
    set cmd [lindex $c 0]
    set a [lindex $c 2];set b [lindex $c 4]
    if {$cmd eq "set_false_path"} {
        incr false
        expect {[llength $a]==1 && [llength $b]==1} "control only"
        expect {[regexp {_sync\[0\]$} [lindex $b 0]]} "first stage only"
    } else {
        incr payload
        expect {[llength $a]==[llength $b] && [llength $a] in {183 186}} "full bundle"
        set per [expr {[llength $a]==183?20.0:13.0}]
        set factor [dict get {set_max_delay 0.5 set_min_delay -1.0 set_max_skew 0.25} $cmd]
        expect {abs([lindex $c 5]-$per*$factor)<0.0001} "wrong receiver-period calculation"
    }
}
expect {$false==6 && $payload==6} "exception coverage"
puts "PASS exact six control endpoints and two complete data bundles; periods 13/20 ns"

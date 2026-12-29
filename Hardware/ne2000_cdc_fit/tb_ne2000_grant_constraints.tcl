# Exact collection and exception recorder only: not actual STA.
set mode [lindex $argv 0]
set script [lindex $argv 1]
set prefix {atlas_ne2000_grant_handoff:grant|}
set registers [dict create]
foreach {base width domain} [list \
    h_launch 192 host d_capture 192 nic h_echo 192 host \
    offer_sync 2 nic commit_sync 2 nic ack_sync 2 host live_sync 2 host reject_sync 2 host \
    h_up_sync 2 nic d_up_sync 2 host h_release 2 host d_release 2 nic] {
    for {set i 0} {$i<$width} {incr i} {dict set registers [format {%s%s[%d]} $prefix $base $i] $domain}
}
foreach {n dom} {h_offer host h_commit host d_ack nic d_live_mark nic d_reject nic} {dict set registers $prefix$n $dom}
set calls {}
proc get_collection_size {x} {llength $x}
proc get_registers {names} {
    global registers mode prefix
    set r {}
    foreach n $names {
        if {$mode eq "missing" && $n eq [format {%sh_echo[191]} $prefix]} continue
        if {$mode eq "missing_reset" && $n eq [format {%sd_release[0]} $prefix]} continue
        if {[dict exists $registers $n]} {
            if {$mode eq "wrong_name" && $n eq [format {%scommit_sync[0]} $prefix]} {lappend r [format {%scommit_sync[1]} $prefix]} else {lappend r $n}
            if {$mode eq "duplicate" && $n eq [format {%sack_sync[0]} $prefix]} {lappend r $n}
        }
    }
    return $r
}
proc foreach_in_collection {var lst body} {upvar 1 $var local;foreach local $lst {uplevel 1 $body}}
proc get_register_info {opt n} {if {$opt ne "-name"} {error option};return $n}
proc get_clocks {args} {
    global mode registers prefix
    if {[llength $args]==2 && [lindex $args 0] eq "-of_objects"} {
        set n [lindex $args 1]
        set clkname [dict get $registers $n]
        if {$mode eq "wrong_clock" && $n eq [format {%sd_capture[191]} $prefix]} {set clkname host}
        if {$mode eq "multi_clock" && $n eq [format {%slive_sync[1]} $prefix]} {return {nic host}}
        return [list $clkname]
    }
    set n [lindex $args 0]
    if {$mode eq "no_clock" && $n eq "nic"} {return {}}
    return [list $n]
}
proc get_clock_info {opt n} {
    global mode
    if {$opt eq "-name"} {return $n}
    if {$opt ne "-period"} {error option}
    if {$mode eq "bad_period" && $n eq "nic"} {return 0}
    return [dict get {host 13.0 nic 20.0} $n]
}
foreach cmd {set_false_path set_max_delay set_min_delay set_max_skew} {
    proc $cmd {args} [format {global calls;lappend calls [linsert $args 0 %s]} $cmd]
}
proc expect {b why} {if {![uplevel 1 [list expr $b]]} {error $why}}
source $script
set code [catch {atlas_ne2000_grant_constraints $prefix host [expr {$mode eq "same_clock"?"host":"nic"}]} msg]
if {$mode ne "good"} {
    expect {$code != 0 && [llength $calls]==0} "bad selection must fail before any exceptions: $mode $msg"
    puts "Rejected $mode";exit
}
expect {$code==0} "constraint invocation failed: $msg"
expect {[llength $calls]==13} "seven controls plus six bundle exceptions"
set controls {};set payload {}
foreach c $calls {
    set cmd [lindex $c 0];set from [lindex $c 2];set to [lindex $c 4]
    if {$cmd eq "set_false_path"} {
        expect {[llength $from]==1&&[llength $to]==1&&[regexp {_sync\[0\]$} [lindex $to 0]]} "first scalar stage only"
        expect {[dict get $registers [lindex $from 0]] ne [dict get $registers [lindex $to 0]]} "cross clock only"
        lappend controls [lindex $to 0]
    } else {
        expect {[llength $from]==192&&[llength $to]==192} "full bundle"
        set per [dict get {host 13.0 nic 20.0} [dict get $registers [lindex $to 0]]]
        set factor [dict get {set_max_delay 0.5 set_min_delay -1.0 set_max_skew 0.25} $cmd]
        expect {abs([lindex $c 5]-$per*$factor)<0.0001} "receiver-clock period"
        for {set i 0} {$i<192} {incr i} {
            expect {[regexp [format {\[%d\]$} $i] [lindex $from $i]]&&[regexp [format {\[%d\]$} $i] [lindex $to $i]]} "ordered endpoint vectors"
        }
        lappend payload [list $cmd [lindex $to 0]]
    }
}
expect {[llength [lsort -unique $controls]]==7&&[llength [lsort -unique $payload]]==6} "complete coverage"
puts "PASS seven scalar controls and two 192-bit budgets; periods 13/20 ns"

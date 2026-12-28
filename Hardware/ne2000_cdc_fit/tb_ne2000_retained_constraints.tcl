# Mock exact collections / command recorder, not TimeQuest/STA.
set mode [lindex $argv 0]
set script [lindex $argv 1]
set outer {atlas_ne2000_retained_frontend:bridge|}
set prefix "${outer}atlas_ne2000_three_clock_frontend:nic|"
set l "${outer}atlas_ne2000_hps_loss:reset_source|"
set owner "${outer}atlas_ne2000_admin_owner:owner|"
set core "${prefix}atlas_ne2000_supervised_frontend:core|"
set o "${core}atlas_ne2000_host_cdc_frontend:nic|"
set t "${o}atlas_ne2000_cdc_mailbox:transport|"
set a "${prefix}atlas_ne2000_admin_cdc:admin_transport|atlas_ne2000_cdc_mailbox:admin_mailbox|"
set s "${core}atlas_ne2000_supervisor:supervisor|"
set registers [dict create]
proc vec {base width domain} {
    global registers
    for {set i 0} {$i<$width} {incr i} {dict set registers [format {%s[%d]} $base $i] $domain}
}
foreach {base width domain} [list \
    ${t}h_launch 183 host ${t}d_capture 183 nic ${t}d_launch 186 nic ${t}h_capture 186 host \
    ${a}h_launch 195 admin ${a}d_capture 195 nic ${a}d_launch 397 nic ${a}h_capture 397 admin \
    ${t}request_sync 2 nic ${t}response_sync 2 host ${t}h_up_sync 2 nic ${t}d_up_sync 2 host \
    ${a}request_sync 2 nic ${a}response_sync 2 admin ${a}h_up_sync 2 nic ${a}d_up_sync 2 admin \
    ${o}run_sync 2 host ${o}ack_sync 2 nic \
    ${t}h_reset_release 2 host ${t}d_reset_release 2 nic ${o}h_control_release 2 host ${o}d_control_release 2 nic \
    ${a}h_reset_release 2 admin ${a}d_reset_release 2 nic] {vec $base $width $domain}
foreach {n dom} [list ${t}req_toggle host ${t}reply_toggle nic ${a}req_toggle admin ${a}reply_toggle nic \
    ${o}run_enable nic ${o}ack host ${s}reset_q nic] {dict set registers $n $dom}
foreach {base width domain} [list     ${l}reset_hold 2 nic ${l}reset_sample 2 nic     ${owner}view_lifetime 64 admin ${owner}view_generation 64 admin ${owner}last_id 64 admin     ${owner}view_state 3 admin ${owner}view_key 195 admin ${owner}view_response 397 admin] {
    vec $base $width $domain
}
foreach {n dom} [list ${l}loss nic ${owner}view_response_valid admin ${owner}generation_exhausted admin     ${owner}identity_fault admin ${owner}offer_armed admin ${owner}retire_armed admin ${owner}fence_q admin] {
    dict set registers $n $dom
}
set calls {}
proc get_collection_size {x} {llength $x}
proc get_registers {names} {
    global registers mode a l owner
    set r {}
    foreach n $names {
        if {$mode eq "missing" && $n eq [format {%sh_launch[17]} $a]} continue
        if {$mode eq "missing_loss" && $n eq "${l}loss"} continue
        if {$mode eq "missing_hold" && $n eq [format {%sreset_hold[1]} $l]} continue
        if {$mode eq "missing_owner" && $n eq [format {%sview_response[396]} $owner]} continue
        if {$mode eq "missing_reset" && [string match {*supervisor:supervisor|reset_q} $n]} continue
        if {[dict exists $registers $n]} {
            if {$mode eq "wrong_name" && $n eq [format {%srequest_sync[0]} $a]} {
                lappend r [format {%srequest_sync[1]} $a]
            } else {lappend r $n}
            if {$mode eq "duplicate" && $n eq [format {%sresponse_sync[0]} $a]} {lappend r $n}
        }
    }
    return $r
}
proc foreach_in_collection {var lst body} {upvar 1 $var local;foreach local $lst {uplevel 1 $body}}
proc get_register_info {opt n} {if {$opt ne "-name"} {error option};return $n}
proc get_clocks {args} {
    global mode registers a l owner
    if {[llength $args]==2 && [lindex $args 0] eq "-of_objects"} {
        set n [lindex $args 1]
        set c [dict get $registers $n]
        if {$mode eq "wrong_owner_clock" && $n eq [format {%slast_id[63]} $owner]} {set c nic}
        if {$mode eq "wrong_loss_clock" && $n eq [format {%sreset_sample[0]} $l]} {set c admin}
        if {$mode eq "wrong_clock" && $n eq [format {%sh_capture[396]} $a]} {set c host}
        if {$mode eq "multi_clock" && $n eq [format {%sh_up_sync[1]} $a]} {return {nic admin}}
        return [list $c]
    }
    set n [lindex $args 0]
    if {$mode eq "no_clock" && $n eq "admin"} {return {}}
    return [list $n]
}
proc get_clock_info {opt n} {
    global mode
    if {$opt eq "-name"} {return $n}
    if {$opt ne "-period"} {error option}
    if {$mode eq "bad_period" && $n eq "admin"} {return 0}
    return [dict get {host 13.0 nic 20.0 admin 17.0} $n]
}
foreach cmd {set_false_path set_max_delay set_min_delay set_max_skew} {
    proc $cmd {args} [format {global calls;lappend calls [linsert $args 0 %s]} $cmd]
}
proc expect {b why} {if {![uplevel 1 [list expr $b]]} {error $why}}
source $script
set code [catch {atlas_ne2000_retained_constraints $outer host nic [expr {$mode eq "same_clock"?"host":"admin"}]} msg]
if {$mode ne "good"} {
    expect {$code != 0 && [llength $calls]==0} "bad selection must fail before any exceptions: $mode $msg"
    puts "Rejected $mode"
    exit
}
expect {$code==0} "constraint invocation failed: $msg"
expect {[llength $calls]==22} "ten controls plus twelve bundle exceptions"
set controls {}; set payload {}
foreach c $calls {
    set cmd [lindex $c 0];set from [lindex $c 2];set to [lindex $c 4]
    if {$cmd eq "set_false_path"} {
        expect {[llength $from]==1&&[llength $to]==1} "control only"
        expect {[regexp {_sync\[0\]$} [lindex $to 0]]} "first stage only"
        expect {[dict get $registers [lindex $from 0]] ne [dict get $registers [lindex $to 0]]} "cross-clock only"
        lappend controls [lindex $to 0]
    } else {
        set w [llength $from]
        expect {$w==[llength $to]&&$w in {183 186 195 397}} "full bundle"
        set per [dict get {183 20.0 186 13.0 195 20.0 397 17.0} $w]
        set factor [dict get {set_max_delay 0.5 set_min_delay -1.0 set_max_skew 0.25} $cmd]
        expect {abs([lindex $c 5]-$per*$factor)<0.0001} "wrong receiver-clock period"
        for {set i 0} {$i<$w} {incr i} {
            expect {[regexp [format {\[%d\]$} $i] [lindex $from $i]]&&[regexp [format {\[%d\]$} $i] [lindex $to $i]]} "ordered endpoint vectors"
        }
        lappend payload [list $cmd $w]
    }
}
expect {[llength [lsort -unique $controls]]==10&&[llength [lsort -unique $payload]]==12} "complete unique coverage"
puts "PASS ten scalar control cuts and four complete data budgets; periods 13/20/17 ns"

# Mock exact collections / command recorder, not TimeQuest/STA.
set mode [lindex $argv 0]
set script [lindex $argv 1]
set prefix {atlas_ne2000_bulk_remote_frontend:bridge|}
set r "${prefix}atlas_ne2000_bulk_rx_remote_frontend:rx|"
set xunit "${prefix}atlas_ne2000_bulk_tx_cdc:tx|"
set x "${xunit}atlas_ne2000_cdc_mailbox:mailbox_inst|"
set o "${r}atlas_ne2000_bulk_stage_cdc_frontend:staged|"
set stage "${o}atlas_ne2000_bulk_stage_cdc:staging|"
set t "${stage}atlas_ne2000_cdc_mailbox:mailbox_inst|"
set control "${r}atlas_ne2000_bulk_launch_cdc:control|"
set c "${control}atlas_ne2000_cdc_mailbox:mailbox_inst|"
set registers [dict create]
proc vec {base width domain} {
    global registers
    for {set i 0} {$i<$width} {incr i} {dict set registers [format {%s[%d]} $base $i] $domain}
}
foreach {base width domain} [list \
    ${t}h_launch 315 host ${t}d_capture 315 nic ${t}d_launch 302 nic ${t}h_capture 302 host \
    ${o}h_stop_bundle 193 host ${o}d_stop_bundle 193 nic \
    ${c}h_launch 267 host ${c}d_capture 267 nic ${c}d_launch 276 nic ${c}h_capture 276 host \
    ${t}request_sync 2 nic ${t}response_sync 2 host ${t}h_up_sync 2 nic ${t}d_up_sync 2 host \
    ${o}run_sync 2 host ${o}ack_sync 2 nic ${o}idle_sync 2 nic \
    ${c}request_sync 2 nic ${c}response_sync 2 host ${c}h_up_sync 2 nic ${c}d_up_sync 2 host \
    ${r}c_run_sync 2 host ${r}c_ack_sync 2 nic ${r}c_idle_sync 2 nic \
    ${t}h_reset_release 2 host ${t}d_reset_release 2 nic ${c}h_reset_release 2 host ${c}d_reset_release 2 nic \
    ${o}h_control_release 2 host ${o}d_control_release 2 nic ${stage}h_release 2 host ${stage}d_release 2 nic \
    ${control}h_release 2 host ${control}d_release 2 nic ${r}c_h_release 2 host ${r}c_d_release 2 nic \
    ${x}h_launch 268 host ${x}d_capture 268 nic ${x}d_launch 386 nic ${x}h_capture 386 host \
    ${x}request_sync 2 nic ${x}response_sync 2 host ${x}h_up_sync 2 nic ${x}d_up_sync 2 host \
    ${prefix}t_run_sync 2 host ${prefix}t_ack_sync 2 nic ${prefix}t_idle_sync 2 nic \
    ${x}h_reset_release 2 host ${x}d_reset_release 2 nic ${xunit}h_release 2 host ${xunit}d_release 2 nic \
    ${prefix}t_h_release 2 host ${prefix}t_d_release 2 nic] {vec $base $width $domain}
foreach {n dom} [list ${t}req_toggle host ${t}reply_toggle nic ${c}req_toggle host ${c}reply_toggle nic \
    ${o}run_enable nic ${o}ack host ${o}h_idle_proof host ${r}c_run_enable nic ${r}c_ack host ${r}c_idle_proof host \
    ${x}req_toggle host ${x}reply_toggle nic ${prefix}t_run_enable nic ${prefix}t_ack host ${prefix}t_idle_proof host] {dict set registers $n $dom}
set calls {}
proc get_collection_size {x} {llength $x}
proc get_registers {names} {
    global registers mode t prefix stage o c control x xunit
    set r {}
    foreach n $names {
        if {$mode eq "missing_tx" && $n eq [format {%sh_capture[385]} $x]} continue
        if {$mode eq "missing_tx_reset" && $n eq [format {%sd_release[1]} $xunit]} continue
        if {$mode eq "missing" && $n eq [format {%sh_launch[266]} $c]} continue
        if {$mode eq "missing_reset" && [string equal $n [format {%sd_release[1]} $control]]} continue
        if {[dict exists $registers $n]} {
            if {$mode eq "wrong_name" && $n eq [format {%srequest_sync[0]} $t]} {
                lappend r [format {%srequest_sync[1]} $t]
            } else {lappend r $n}
            if {$mode eq "duplicate" && $n eq [format {%sresponse_sync[0]} $t]} {lappend r $n}
        }
    }
    return $r
}
proc foreach_in_collection {var lst body} {upvar 1 $var local;foreach local $lst {uplevel 1 $body}}
proc get_register_info {opt n} {if {$opt ne "-name"} {error option};return $n}
proc get_clocks {args} {
    global mode registers t prefix stage o c control x xunit
    if {[llength $args]==2 && [lindex $args 0] eq "-of_objects"} {
        set n [lindex $args 1]
        set clkname [dict get $registers $n]
        if {$mode eq "wrong_tx_clock" && $n eq [format {%sd_capture[267]} $x]} {set clkname host}
        if {$mode eq "wrong_clock" && $n eq [format {%sd_capture[266]} $c]} {set clkname host}
        if {$mode eq "multi_clock" && $n eq [format {%sh_up_sync[1]} $t]} {return {nic host}}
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
set code [catch {atlas_ne2000_bulk_remote_constraints $prefix host [expr {$mode eq "same_clock"?"host":"nic"}]} msg]
if {$mode ne "good"} {
    expect {$code != 0 && [llength $calls]==0} "bad selection must fail before any exceptions: $mode $msg"
    puts "Rejected $mode"
    exit
}
expect {$code==0} "constraint invocation failed: $msg"
expect {[llength $calls]==42} "21 controls plus 21 bundle exceptions"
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
        expect {$w==[llength $to]&&$w in {315 302 193 267 276 268 386}} "full bundle"
        set per [dict get {315 20.0 302 13.0 193 20.0 267 20.0 276 13.0 268 20.0 386 13.0} $w]
        set factor [dict get {set_max_delay 0.5 set_min_delay -1.0 set_max_skew 0.25} $cmd]
        expect {abs([lindex $c 5]-$per*$factor)<0.0001} "wrong receiver-clock period"
        for {set i 0} {$i<$w} {incr i} {
            expect {[regexp [format {\[%d\]$} $i] [lindex $from $i]]&&[regexp [format {\[%d\]$} $i] [lindex $to $i]]} "ordered endpoint vectors"
        }
        lappend payload [list $cmd $w]
    }
}
expect {[llength [lsort -unique $controls]]==21&&[llength [lsort -unique $payload]]==21} "complete unique coverage"
puts "PASS twenty-one scalar control cuts and seven complete data budgets; periods 13/20 ns"

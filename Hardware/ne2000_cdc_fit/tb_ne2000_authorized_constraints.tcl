# Mock exact collections / command recorder, not TimeQuest/STA.
set mode [lindex $argv 0]
set script [lindex $argv 1]
set parent {atlas_ne2000_authorized_remote_frontend:bridge|}
set prefix "${parent}atlas_ne2000_bulk_remote_frontend:core|"
set grant "${parent}atlas_ne2000_grant_handoff:grant|"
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
foreach {base width domain} [list \
    ${grant}h_launch 192 host ${grant}d_capture 192 nic ${grant}h_echo 192 host \
    ${grant}offer_sync 2 nic ${grant}commit_sync 2 nic ${grant}ack_sync 2 host ${grant}live_sync 2 host ${grant}reject_sync 2 host \
    ${grant}h_up_sync 2 nic ${grant}d_up_sync 2 host ${grant}h_release 2 host ${grant}d_release 2 nic] {vec $base $width $domain}
foreach {n dom} {h_offer host h_commit host d_ack nic d_live_mark nic d_reject nic} {dict set registers $grant$n $dom}
set calls {}
set attempts 0
set seen {}
set rx_prefix $r
proc get_collection_size {x} {llength $x}
proc get_registers {names} {
    global registers mode t prefix stage o c control x xunit grant rx_prefix
    set r {}
    foreach n $names {
        if {$mode eq "missing_tx" && $n eq [format {%sh_capture[385]} $x]} continue
        if {$mode eq "missing_tx_reset" && $n eq [format {%sd_release[1]} $xunit]} continue
        if {$mode eq "missing_grant_reset" && $n eq [format {%sd_release[0]} $grant]} continue
        if {$mode eq "late_grant" && $n eq [format {%sh_echo[191]} $grant]} continue
        if {$mode eq "missing_stage2" && $n eq [format {%scommit_sync[1]} $grant]} continue
        if {[dict exists $registers $n]} {
            if {$mode eq "wrong_grant_name" && $n eq [format {%scommit_sync[0]} $grant]} {
                lappend r [format {%scommit_sync[1]} $grant]
            } elseif {$mode eq "cross_alias" && $n eq [format {%sack_sync[0]} $grant]} {
                lappend r [format {%sc_ack_sync[0]} $rx_prefix]
            } else {lappend r $n}
            if {$mode eq "duplicate_grant" && $n eq [format {%sack_sync[0]} $grant]} {lappend r $n}
        }
    }
    return $r
}
proc foreach_in_collection {var lst body} {upvar 1 $var local;foreach local $lst {uplevel 1 $body}}
proc get_register_info {opt n} {if {$opt ne "-name"} {error option};return $n}
proc get_clocks {args} {
    global mode registers grant seen
    if {[llength $args]==2 && [lindex $args 0] eq "-of_objects"} {
        set n [lindex $args 1]
        set clkname [dict get $registers $n]
        dict set seen $n 1
        if {$mode eq "wrong_grant_clock" && $n eq [format {%sd_capture[191]} $grant]} {set clkname host}
        if {$mode eq "multi_clock" && $n eq [format {%slive_sync[1]} $grant]} {return {nic host}}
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
# No candidate may emit even the first exception before *all* expected
# ordinary, reset and grant endpoints have been independently resolved.
foreach cmd {set_false_path set_max_delay set_min_delay set_max_skew} {
    proc $cmd {args} [format {
        global calls registers seen attempts
        incr attempts
        if {![llength $calls] && [lsort [dict keys $seen]] ne [lsort [dict keys $registers]]} {error "incomplete preflight before first exception"}
        lappend calls [linsert $args 0 %s]
    } $cmd]
}
proc expect {b why} {if {![uplevel 1 [list expr $b]]} {error $why}}
source $script
if {$mode eq "no_skew_command"} {rename set_max_skew {}}
# Inject a duplicate or conflicting role in the otherwise valid resolved
# plan, to exercise the combined audit beyond exact endpoint lookup.
if {$mode in {plan_duplicate plan_cross_role plan_wrong_width plan_period}} {
    rename atlas_ne2000_grant_plan real_grant_plan
    proc atlas_ne2000_grant_plan {prefix host nic} {
        global mode
        set plan [real_grant_plan $prefix $host $nic]
        if {$mode eq "plan_period"} {
            dict set plan nic_period 21
        } elseif {$mode eq "plan_wrong_width"} {
            set item [lindex [dict get $plan bundles] 0]
            lset item 1 [lrange [lindex $item 1] 0 190]
            dict set plan bundles [lreplace [dict get $plan bundles] 0 0 $item]
        } else {
            set pairs [dict get $plan controls]
            if {$mode eq "plan_duplicate"} {
                lset pairs 6 [lindex $pairs 0]
            } else {
                set from [lindex [lindex $pairs 0] 0]
                lset pairs 0 [list $from [lindex [dict get $plan second_stages] 1]]
            }
            dict set plan controls $pairs
        }
        return $plan
    }
}
set p [expr {$mode eq "bad_prefix"?[string trimright $parent "|"]:$parent}]
set nic [expr {$mode eq "same_clock"?"host":"nic"}]
set code [catch {atlas_ne2000_authorized_constraints $p host $nic} msg]
if {$mode ne "good"} {
    expect {$code != 0 && $attempts==0 && [llength $calls]==0} "bad selection must fail before any exceptions: $mode $msg"
    puts "Rejected $mode";exit
}
expect {$code==0} "combined constraint invocation failed: $msg"
expect {[llength $calls]==55 && $attempts==55} "28 scalar controls + 27 bank timing constraints"
set controls {};set payload {}
foreach call $calls {
    set cmd [lindex $call 0];set from [lindex $call 2];set to [lindex $call 4]
    if {$cmd eq "set_false_path"} {
        expect {[llength $from]==1&&[llength $to]==1} "scalar only"
        expect {[regexp {_sync\[0\]$} [lindex $to 0]]} "first stage only"
        expect {[dict get $registers [lindex $from 0]] ne [dict get $registers [lindex $to 0]]} "cross clock only"
        lappend controls [lindex $to 0]
    } else {
        set w [llength $from]
        expect {$w==[llength $to]&&$w in {315 302 193 267 276 268 386 192}} "full bank"
        set per [dict get {host 13.0 nic 20.0} [dict get $registers [lindex $to 0]]]
        set factor [dict get {set_max_delay 0.5 set_min_delay -1.0 set_max_skew 0.25} $cmd]
        expect {abs([lindex $call 5]-$per*$factor)<0.0001} "receiver-clock period"
        for {set i 0} {$i<$w} {incr i} {
            expect {[regexp [format {\[%d\]$} $i] [lindex $from $i]]&&[regexp [format {\[%d\]$} $i] [lindex $to $i]]} "ordered bank"
            expect {[dict get $registers [lindex $from $i]] ne [dict get $registers [lindex $to $i]]} "cross clock bank"
        }
        lappend payload [list $cmd $from $to]
    }
}
expect {[llength [lsort -unique $controls]]==28&&[llength [lsort -unique $payload]]==27} "complete unique endpoint coverage"
puts "PASS complete combined preflight: 28 scalar controls, nine banks, 2391 bits, 20 reset chains"

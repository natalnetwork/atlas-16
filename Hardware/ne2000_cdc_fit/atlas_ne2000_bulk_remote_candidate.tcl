# REVIEW ONLY: optional actual three-lane two-clock duplex NIC composition.
# Requires two real clock objects and exact post-fit register names.
# No board QSF inclusion, no reset exception; review the routed
# async-assert/sync-release recovery/removal and role binding separately.
source [file join [file dirname [info script]] atlas_ne2000_cdc_candidate.tcl]
proc atlas_ne2000_bulk_remote_plan {prefix host_clock nic_clock} {
    if {$host_clock eq $nic_clock} {error "NE2000 bulk CDC requires distinct real clock objects"}
    if {$prefix ne "" && [string index $prefix end] ne "|"} {error "NE2000 hierarchy prefix must end in |"}
    set hp [atlas_ne2000_clock_period $host_clock]
    set np [atlas_ne2000_clock_period $nic_clock]
    set r "${prefix}atlas_ne2000_bulk_rx_remote_frontend:rx|"
    set xunit "${prefix}atlas_ne2000_bulk_tx_cdc:tx|"
    set x "${xunit}atlas_ne2000_cdc_mailbox:mailbox_inst|"
    set o "${r}atlas_ne2000_bulk_stage_cdc_frontend:staged|"
    set s "${o}atlas_ne2000_bulk_stage_cdc:staging|"
    set control "${r}atlas_ne2000_bulk_launch_cdc:control|"
    set c "${control}atlas_ne2000_cdc_mailbox:mailbox_inst|"
    set t "${s}atlas_ne2000_cdc_mailbox:mailbox_inst|"
    set controls [list \
        ${t}req_toggle ${t}request_sync $host_clock $nic_clock \
        ${t}reply_toggle ${t}response_sync $nic_clock $host_clock \
        [format {%sh_reset_release[1]} $t] ${t}h_up_sync $host_clock $nic_clock \
        [format {%sd_reset_release[1]} $t] ${t}d_up_sync $nic_clock $host_clock \
        ${o}run_enable ${o}run_sync $nic_clock $host_clock \
        ${o}ack ${o}ack_sync $host_clock $nic_clock \
        ${o}h_idle_proof ${o}idle_sync $host_clock $nic_clock \
        ${c}req_toggle ${c}request_sync $host_clock $nic_clock \
        ${c}reply_toggle ${c}response_sync $nic_clock $host_clock \
        [format {%sh_reset_release[1]} $c] ${c}h_up_sync $host_clock $nic_clock \
        [format {%sd_reset_release[1]} $c] ${c}d_up_sync $nic_clock $host_clock \
        ${r}c_run_enable ${r}c_run_sync $nic_clock $host_clock \
        ${r}c_ack ${r}c_ack_sync $host_clock $nic_clock \
        ${r}c_idle_proof ${r}c_idle_sync $host_clock $nic_clock \
        ${x}req_toggle ${x}request_sync $host_clock $nic_clock \
        ${x}reply_toggle ${x}response_sync $nic_clock $host_clock \
        [format {%sh_reset_release[1]} $x] ${x}h_up_sync $host_clock $nic_clock \
        [format {%sd_reset_release[1]} $x] ${x}d_up_sync $nic_clock $host_clock \
        ${prefix}t_run_enable ${prefix}t_run_sync $nic_clock $host_clock \
        ${prefix}t_ack ${prefix}t_ack_sync $host_clock $nic_clock \
        ${prefix}t_idle_proof ${prefix}t_idle_sync $host_clock $nic_clock]
    set control_pairs {}
    set second_stages {}
    foreach {source chain src dst} $controls {
        set from [atlas_ne2000_exact_regs [list $source] $src]
        set to [atlas_ne2000_exact_regs [list [format {%s[0]} $chain]] $dst]
        lappend second_stages [atlas_ne2000_exact_regs [list [format {%s[1]} $chain]] $dst]
        lappend control_pairs [list $from $to]
    }
    # Even if the fitter merges equivalent reset release chains, stop
    # rather than invent collection matches. Review aliases post-fit.
    set resets {}
    foreach {chain domain} [list \
        ${t}h_reset_release $host_clock ${t}d_reset_release $nic_clock \
        ${s}h_release $host_clock ${s}d_release $nic_clock \
        ${o}h_control_release $host_clock ${o}d_control_release $nic_clock \
        ${c}h_reset_release $host_clock ${c}d_reset_release $nic_clock \
        ${control}h_release $host_clock ${control}d_release $nic_clock \
        ${r}c_h_release $host_clock ${r}c_d_release $nic_clock \
        ${x}h_reset_release $host_clock ${x}d_reset_release $nic_clock \
        ${xunit}h_release $host_clock ${xunit}d_release $nic_clock \
        ${prefix}t_h_release $host_clock ${prefix}t_d_release $nic_clock] {
        lappend resets [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $chain 2] $domain]
    }
    set bundles {}
    foreach {launch capture width per src dst} [list \
        ${t}h_launch ${t}d_capture 315 $np $host_clock $nic_clock \
        ${t}d_launch ${t}h_capture 302 $hp $nic_clock $host_clock \
        ${o}h_stop_bundle ${o}d_stop_bundle 193 $np $host_clock $nic_clock \
        ${c}h_launch ${c}d_capture 267 $np $host_clock $nic_clock \
        ${c}d_launch ${c}h_capture 276 $hp $nic_clock $host_clock \
        ${x}h_launch ${x}d_capture 268 $np $host_clock $nic_clock \
        ${x}d_launch ${x}h_capture 386 $hp $nic_clock $host_clock] {
        set from [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $launch $width] $src]
        set to [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $capture $width] $dst]
        lappend bundles [list $from $to $per]
    }
    return [dict create controls $control_pairs second_stages $second_stages resets $resets bundles $bundles host_period $hp nic_period $np]
}
# Compatibility entry point: complete this candidate's local preflight
# before emitting. Combined wrappers use the no-side-effect plan above.
proc atlas_ne2000_bulk_remote_constraints {prefix host_clock nic_clock} {
    set plan [atlas_ne2000_bulk_remote_plan $prefix $host_clock $nic_clock]
    atlas_ne2000_emit_candidate [dict get $plan controls] [dict get $plan bundles]
    puts "NE2000 remote duplex candidate: 21 controls, 2007 bundled bits; host [dict get $plan host_period], NIC [dict get $plan nic_period] ns; separate reset review required"
}

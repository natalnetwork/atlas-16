# REVIEW ONLY: optional actual two-clock bulk-stage NIC composition.
# Requires two real clock objects and exact post-fit register names.
# No board QSF inclusion, no reset exception; review the routed
# async-assert/sync-release recovery/removal and role binding separately.
source [file join [file dirname [info script]] atlas_ne2000_cdc_candidate.tcl]
proc atlas_ne2000_bulk_stage_constraints {prefix host_clock nic_clock} {
    if {$host_clock eq $nic_clock} {error "NE2000 bulk CDC requires distinct real clock objects"}
    if {$prefix ne "" && [string index $prefix end] ne "|"} {error "NE2000 hierarchy prefix must end in |"}
    set hp [atlas_ne2000_clock_period $host_clock]
    set np [atlas_ne2000_clock_period $nic_clock]
    set s "${prefix}atlas_ne2000_bulk_stage_cdc:staging|"
    set t "${s}atlas_ne2000_cdc_mailbox:mailbox_inst|"
    set controls [list \
        ${t}req_toggle ${t}request_sync $host_clock $nic_clock \
        ${t}reply_toggle ${t}response_sync $nic_clock $host_clock \
        [format {%sh_reset_release[1]} $t] ${t}h_up_sync $host_clock $nic_clock \
        [format {%sd_reset_release[1]} $t] ${t}d_up_sync $nic_clock $host_clock \
        ${prefix}run_enable ${prefix}run_sync $nic_clock $host_clock \
        ${prefix}ack ${prefix}ack_sync $host_clock $nic_clock \
        ${prefix}h_idle_proof ${prefix}idle_sync $host_clock $nic_clock]
    set control_pairs {}
    foreach {source chain src dst} $controls {
        set from [atlas_ne2000_exact_regs [list $source] $src]
        set to [atlas_ne2000_exact_regs [list [format {%s[0]} $chain]] $dst]
        atlas_ne2000_exact_regs [list [format {%s[1]} $chain]] $dst
        lappend control_pairs [list $from $to]
    }
    # Even if the fitter merges equivalent reset release chains, stop
    # rather than invent collection matches. Review aliases post-fit.
    foreach {chain domain} [list \
        ${t}h_reset_release $host_clock ${t}d_reset_release $nic_clock \
        ${s}h_release $host_clock ${s}d_release $nic_clock \
        ${prefix}h_control_release $host_clock ${prefix}d_control_release $nic_clock] {
        atlas_ne2000_exact_regs [atlas_ne2000_vector_names $chain 2] $domain
    }
    set bundles {}
    foreach {launch capture width per src dst} [list \
        ${t}h_launch ${t}d_capture 315 $np $host_clock $nic_clock \
        ${t}d_launch ${t}h_capture 302 $hp $nic_clock $host_clock \
        ${prefix}h_stop_bundle ${prefix}d_stop_bundle 193 $np $host_clock $nic_clock] {
        set from [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $launch $width] $src]
        set to [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $capture $width] $dst]
        lappend bundles [list $from $to $per]
    }
    # Preflight complete before emitting any exception. First-stage cuts
    # only. Candidate receiving-clock budgets, not proof of actual fit.
    foreach pair $control_pairs {
        lassign $pair from to
        set_false_path -from $from -to $to
    }
    foreach bundle $bundles {
        lassign $bundle from to per
        set_max_delay -from $from -to $to [expr {0.5*$per}]
        set_min_delay -from $from -to $to [expr {-1.0*$per}]
        set_max_skew -from $from -to $to [expr {0.25*$per}]
    }
    puts "NE2000 bulk-stage candidate: 7 controls, 810 bundled bits; host $hp, NIC $np ns; separate reset review required"
}

# REVIEW ONLY: optional actual three-clock NE2000 hierarchy.
# Requires three real clock objects and exact post-fit register names.
# Neither this file nor the ordinary-only candidate is in a board QSF.
# No constraint for reset_q/loss fanout is inferred here; reset recovery,
# removal, assertion and the guarded output/enable mask must be reviewed.
source [file join [file dirname [info script]] atlas_ne2000_cdc_candidate.tcl]

proc atlas_ne2000_three_clock_constraints {prefix host_clock nic_clock admin_clock} {
    if {[llength [lsort -unique [list $host_clock $nic_clock $admin_clock]]] != 3} {
        error "NE2000 three-clock CDC requires distinct real clock objects"
    }
    if {$prefix ne "" && [string index $prefix end] ne "|"} {
        error "NE2000 hierarchy prefix must end in |"
    }
    set hp [atlas_ne2000_clock_period $host_clock]
    set np [atlas_ne2000_clock_period $nic_clock]
    set ap [atlas_ne2000_clock_period $admin_clock]
    set core "${prefix}atlas_ne2000_supervised_frontend:core|"
    set o "${core}atlas_ne2000_host_cdc_frontend:nic|"
    set t "${o}atlas_ne2000_cdc_mailbox:transport|"
    set a "${prefix}atlas_ne2000_admin_cdc:admin_transport|atlas_ne2000_cdc_mailbox:admin_mailbox|"
    set s "${core}atlas_ne2000_supervisor:supervisor|"
    set controls [list \
        ${t}req_toggle ${t}request_sync $host_clock $nic_clock \
        ${t}reply_toggle ${t}response_sync $nic_clock $host_clock \
        [format {%sh_reset_release[1]} $t] ${t}h_up_sync $host_clock $nic_clock \
        [format {%sd_reset_release[1]} $t] ${t}d_up_sync $nic_clock $host_clock \
        ${o}run_enable ${o}run_sync $nic_clock $host_clock \
        ${o}ack ${o}ack_sync $host_clock $nic_clock \
        ${a}req_toggle ${a}request_sync $admin_clock $nic_clock \
        ${a}reply_toggle ${a}response_sync $nic_clock $admin_clock \
        [format {%sh_reset_release[1]} $a] ${a}h_up_sync $admin_clock $nic_clock \
        [format {%sd_reset_release[1]} $a] ${a}d_up_sync $nic_clock $admin_clock]
    # All exact endpoint names/clocks, including downstream sync stages
    # and local reset release chains, preflight before ANY exception.
    set control_pairs {}
    foreach {source chain src dst} $controls {
        set from [atlas_ne2000_exact_regs [list $source] $src]
        set to [atlas_ne2000_exact_regs [list [format {%s[0]} $chain]] $dst]
        atlas_ne2000_exact_regs [list [format {%s[1]} $chain]] $dst
        lappend control_pairs [list $from $to]
    }
    foreach {chain domain} [list \
        ${t}h_reset_release $host_clock ${t}d_reset_release $nic_clock \
        ${o}h_control_release $host_clock ${o}d_control_release $nic_clock \
        ${a}h_reset_release $admin_clock ${a}d_reset_release $nic_clock] {
        atlas_ne2000_exact_regs [atlas_ne2000_vector_names $chain 2] $domain
    }
    atlas_ne2000_exact_regs [list ${s}reset_q] $nic_clock
    set bundles {}
    foreach {launch capture width per src dst} [list \
        ${t}h_launch ${t}d_capture 183 $np $host_clock $nic_clock \
        ${t}d_launch ${t}h_capture 186 $hp $nic_clock $host_clock \
        ${a}h_launch ${a}d_capture 195 $np $admin_clock $nic_clock \
        ${a}d_launch ${a}h_capture 397 $ap $nic_clock $admin_clock] {
        set from [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $launch $width] $src]
        set to [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $capture $width] $dst]
        lappend bundles [list $from $to $per]
    }
    # First stage ONLY, 10 scalar launch-to-stage-0 paths.
    foreach pair $control_pairs {
        lassign $pair from to
        set_false_path -from $from -to $to
    }
    # Conservative receiving-clock candidate budgets; not proof of fit.
    foreach bundle $bundles {
        lassign $bundle from to per
        set_max_delay -from $from -to $to [expr {0.5*$per}]
        set_min_delay -from $from -to $to [expr {-1.0*$per}]
        set_max_skew -from $from -to $to [expr {0.25*$per}]
    }
    puts "NE2000 three-clock candidate: 10 controls, 961 bundled bits; ordinary $hp, NIC $np, admin $ap ns; separate reset review required"
}

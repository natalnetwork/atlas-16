# REVIEW ONLY: trusted grant preparation and exact echo, not application
# data or a live HPS route. Call only with verified post-fit names/clocks.
source [file join [file dirname [info script]] atlas_ne2000_cdc_candidate.tcl]
proc atlas_ne2000_grant_plan {prefix host_clock nic_clock} {
    if {$host_clock eq $nic_clock} {error "NE2000 grant CDC requires distinct real clock objects"}
    if {$prefix ne "" && [string index $prefix end] ne "|"} {error "NE2000 hierarchy prefix must end in |"}
    set hp [atlas_ne2000_clock_period $host_clock]
    set np [atlas_ne2000_clock_period $nic_clock]
    set controls [list \
        ${prefix}h_offer ${prefix}offer_sync $host_clock $nic_clock \
        ${prefix}h_commit ${prefix}commit_sync $host_clock $nic_clock \
        ${prefix}d_ack ${prefix}ack_sync $nic_clock $host_clock \
        ${prefix}d_live_mark ${prefix}live_sync $nic_clock $host_clock \
        ${prefix}d_reject ${prefix}reject_sync $nic_clock $host_clock \
        [format {%sh_release[1]} $prefix] ${prefix}h_up_sync $host_clock $nic_clock \
        [format {%sd_release[1]} $prefix] ${prefix}d_up_sync $nic_clock $host_clock]
    set candidates {}
    set second_stages {}
    foreach {src chain from_clock to_clock} $controls {
        set a [atlas_ne2000_exact_regs [list $src] $from_clock]
        set b [atlas_ne2000_exact_regs [list [format {%s[0]} $chain]] $to_clock]
        lappend second_stages [atlas_ne2000_exact_regs [list [format {%s[1]} $chain]] $to_clock]
        lappend candidates [list $a $b]
    }
    set resets {}
    foreach {r clk} [list ${prefix}h_release $host_clock ${prefix}d_release $nic_clock] {
        lappend resets [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $r 2] $clk]
    }
    set bundles {}
    foreach {launch capture per src dst} [list \
        ${prefix}h_launch ${prefix}d_capture $np $host_clock $nic_clock \
        ${prefix}d_capture ${prefix}h_echo $hp $nic_clock $host_clock] {
        set a [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $launch 192] $src]
        set b [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $capture 192] $dst]
        lappend bundles [list $a $b $per]
    }
    return [dict create controls $candidates second_stages $second_stages resets $resets bundles $bundles host_period $hp nic_period $np]
}
# Compatibility entry point: complete this candidate's local preflight
# before emitting. Combined wrappers use the no-side-effect plan above.
proc atlas_ne2000_grant_constraints {prefix host_clock nic_clock} {
    set plan [atlas_ne2000_grant_plan $prefix $host_clock $nic_clock]
    atlas_ne2000_emit_candidate [dict get $plan controls] [dict get $plan bundles]
    puts "NE2000 grant candidate: 7 scalar controls, 384 bundled bits; host [dict get $plan host_period], NIC [dict get $plan nic_period] ns; separate reset review required"
}

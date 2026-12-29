# Review-only candidate for Quartus Prime Standard/TimeQuest.
# The future physical integration must explicitly call the procedure
# after defining both REAL clocks. Not sourced by any active board QSF.
# No clock group exceptions; missing, duplicated, renamed or merged
# endpoints are an error requiring netlist review, not wildcard fallback.
proc atlas_ne2000_exact_regs {names expected_clock} {
    set selected [get_registers $names]
    if {[get_collection_size $selected] != [llength $names]} {
        error "NE2000 CDC register count differs for [lindex $names 0]"
    }
    set actual {}
    foreach_in_collection reg $selected {
        set name [get_register_info -name $reg]
        lappend actual $name
        set clocks [get_clocks -of_objects $reg]
        if {[get_collection_size $clocks] != 1} {error "NE2000 register clock absent/ambiguous: $name"}
        foreach_in_collection c $clocks {
            if {[get_clock_info -name $c] ne $expected_clock} {error "NE2000 register clock differs: $name"}
        }
    }
    if {[lsort $actual] ne [lsort $names]} {
        error "NE2000 CDC register identity differs for [lindex $names 0]"
    }
    return $selected
}
proc atlas_ne2000_vector_names {base width} {
    set result {}
    for {set i 0} {$i<$width} {incr i} {lappend result [format {%s[%d]} $base $i]}
    return $result
}
proc atlas_ne2000_clock_period {clock_name} {
    set matches [get_clocks [list $clock_name]]
    if {[get_collection_size $matches] != 1} {error "NE2000 clock missing or ambiguous: $clock_name"}
    foreach_in_collection c $matches {
        if {[get_clock_info -name $c] ne $clock_name} {error "NE2000 wrong clock: $clock_name"}
        set p [get_clock_info -period $c]
    }
    if {![string is double -strict $p] || !($p>0 && $p<1000000)} {error "NE2000 invalid clock period"}
    return $p
}
proc atlas_ne2000_cdc_constraints {prefix host_clock nic_clock} {
    if {$host_clock eq $nic_clock} {error "NE2000 CDC requires two distinct real clock objects"}
    if {$prefix ne "" && [string index $prefix end] ne "|"} {error "NE2000 hierarchy prefix must end in |"}
    set hp [atlas_ne2000_clock_period $host_clock]
    set np [atlas_ne2000_clock_period $nic_clock]
    set t "${prefix}atlas_ne2000_cdc_mailbox:transport|"
    set controls [list ${t}req_toggle "${t}request_sync" $host_clock $nic_clock \
        ${t}reply_toggle "${t}response_sync" $nic_clock $host_clock \
        [format {%sh_reset_release[1]} $t] "${t}h_up_sync" $host_clock $nic_clock \
        [format {%sd_reset_release[1]} $t] "${t}d_up_sync" $nic_clock $host_clock \
        ${prefix}run_enable "${prefix}run_sync" $nic_clock $host_clock \
        ${prefix}ack "${prefix}ack_sync" $host_clock $nic_clock]
    # Preflight all endpoints, including downstream stages that must remain
    # ordinarily timed and all reset release stages. No partial application.
    set control_pairs {}
    foreach {source chain src dst} $controls {
        set a [atlas_ne2000_exact_regs [list $source] $src]
        set b [atlas_ne2000_exact_regs [list [format {%s[0]} $chain]] $dst]
        atlas_ne2000_exact_regs [list [format {%s[1]} $chain]] $dst
        lappend control_pairs [list $a $b]
    }
    foreach {chain domain} [list ${t}h_reset_release $host_clock ${t}d_reset_release $nic_clock ${prefix}h_control_release $host_clock ${prefix}d_control_release $nic_clock] {
        atlas_ne2000_exact_regs [atlas_ne2000_vector_names $chain 2] $domain
    }
    set bundles {}
    foreach {launch capture width per src dst} [list ${t}h_launch ${t}d_capture 183 $np $host_clock $nic_clock ${t}d_launch ${t}h_capture 186 $hp $nic_clock $host_clock] {
        set a [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $launch $width] $src]
        set b [atlas_ne2000_exact_regs [atlas_ne2000_vector_names $capture $width] $dst]
        lappend bundles [list $a $b $per]
    }

    # Only the first stage of the six single-bit control crossings is
    # asynchronous. No blanket cut; sync[0] -> sync[1], local asynchronous
    # reset deassertion, and all downstream functional paths remain timed.
    foreach pair $control_pairs {
        lassign $pair a b
        set_false_path -from $a -to $b
    }
    # Bundled data is NOT false-pathed. Conservative candidate path budget:
    # 0.5 receiving period (max), -1 period (min exception relaxes the
    # arbitrary async hold relationship), 0.25 period inter-bit skew.
    # TimeQuest max/min include clock latency; physical report MUST also
    # independently verify datapath delay plus setup/uncertainty margin.
    foreach bundle $bundles {
        lassign $bundle a b per
        set_max_delay -from $a -to $b [expr {0.5*$per}]
        set_min_delay -from $a -to $b [expr {-1.0*$per}]
        set_max_skew -from $a -to $b [expr {0.25*$per}]
    }
    puts "NE2000 CDC candidate: 6 control paths, 183+186 data paths; host $hp ns, NIC $np ns"
}

# Collections are TimeQuest handles, not assumed Tcl lists. Inspect
# names through the vendor's collection iterator for a cross-plan audit.
proc atlas_ne2000_collection_names {selected} {
    set names {}
    foreach_in_collection reg $selected {
        lappend names [get_register_info -name $reg]
    }
    return $names
}
proc atlas_ne2000_emit_candidate {controls bundles} {
    # Preflight availability of every required command, too. A vendor
    # failure *during* application invalidates that STA session; no
    # rollback/physical acceptance is claimed here.
    foreach name {set_false_path set_max_delay set_min_delay set_max_skew} {
        if {![llength [info commands $name]]} {error "NE2000 timing command unavailable: $name"}
    }
    foreach pair $controls {
        lassign $pair from to
        set_false_path -from $from -to $to
    }
    foreach bundle $bundles {
        lassign $bundle from to per
        set_max_delay -from $from -to $to [expr {0.5*$per}]
        set_min_delay -from $from -to $to [expr {-1.0*$per}]
        set_max_skew -from $from -to $to [expr {0.25*$per}]
    }
}

# REVIEW ONLY: candidate for the optional actual authorized three-lane
# NE2000 composition. No board QSF inclusion or physical release.
# Resolve BOTH complete child plans before emitting even one exception.
source [file join [file dirname [info script]] atlas_ne2000_bulk_remote_candidate.tcl]
source [file join [file dirname [info script]] atlas_ne2000_grant_candidate.tcl]

proc atlas_ne2000_intersection {a b} {
    set lookup [dict create]
    foreach n $b {dict set lookup $n 1}
    set result {}
    foreach n $a {if {[dict exists $lookup $n]} {lappend result $n}}
    return [lsort -unique $result]
}
proc atlas_ne2000_require_unique {names count role} {
    if {[llength $names]!=$count || [llength [lsort -unique $names]]!=$count} {
        error "NE2000 authorized candidate: incomplete or repeated $role"
    }
}
proc atlas_ne2000_authorized_constraints {prefix host_clock nic_clock} {
    if {$host_clock eq $nic_clock} {error "NE2000 authorized CDC requires distinct clocks"}
    if {$prefix ne "" && [string index $prefix end] ne "|"} {error "NE2000 hierarchy prefix must end in |"}
    set core "${prefix}atlas_ne2000_bulk_remote_frontend:core|"
    set grant "${prefix}atlas_ne2000_grant_handoff:grant|"
    # The child planners select canonical, exact register identities and
    # validate clock ownership. Neither emits timing exceptions.
    set a [atlas_ne2000_bulk_remote_plan $core $host_clock $nic_clock]
    set b [atlas_ne2000_grant_plan $grant $host_clock $nic_clock]
    foreach period {host_period nic_period} {
        if {[dict get $a $period] != [dict get $b $period]} {error "NE2000 inconsistent clock period across children"}
    }
    foreach class {controls second_stages resets bundles} {
        set $class [concat [dict get $a $class] [dict get $b $class]]
    }
    if {[llength $controls]!=28 || [llength $second_stages]!=28 || [llength $resets]!=20 || [llength $bundles]!=9} {
        error "NE2000 incomplete authorized crossing inventory"
    }
    set scalar_from {};set scalar_to {};set stage2 {};set reset_names {};set bank_from {};set bank_to {};set widths {}
    foreach pair $controls {
        lassign $pair from to
        lappend scalar_from {*}[atlas_ne2000_collection_names $from]
        lappend scalar_to {*}[atlas_ne2000_collection_names $to]
        if {[get_collection_size $from]!=1 || [get_collection_size $to]!=1} {error "NE2000 scalar pair changed"}
    }
    foreach coll $second_stages {
        if {[get_collection_size $coll]!=1} {error "NE2000 second-stage collection changed"}
        lappend stage2 {*}[atlas_ne2000_collection_names $coll]
    }
    foreach coll $resets {
        if {[get_collection_size $coll]!=2} {error "NE2000 reset release collection changed"}
        lappend reset_names {*}[atlas_ne2000_collection_names $coll]
    }
    foreach bundle $bundles {
        lassign $bundle from to per
        set width [get_collection_size $from]
        if {$width != [get_collection_size $to]} {error "NE2000 bank width changed"}
        lappend widths $width
        lappend bank_from {*}[atlas_ne2000_collection_names $from]
        lappend bank_to {*}[atlas_ne2000_collection_names $to]
    }
    if {[lsort -integer $widths] ne {192 192 193 267 268 276 302 315 386}} {error "NE2000 authorized bank inventory differs"}
    foreach {role names count} [list scalar_source $scalar_from 28 scalar_first $scalar_to 28 scalar_second $stage2 28 reset $reset_names 40 bank_source $bank_from 2391 bank_capture $bank_to 2391] {
        atlas_ne2000_require_unique $names $count $role
    }
    # These are the only legitimate cross-role aliases: the grant echo
    # launches from the prior capture bank; the second reset-release
    # register launches the peer-up indication. No other role may overlap.
    if {[atlas_ne2000_intersection $bank_from $bank_to] ne [lsort [atlas_ne2000_vector_names "${grant}d_capture" 192]]} {
        error "NE2000 unexpected bank role overlap"
    }
    set rx "${core}atlas_ne2000_bulk_rx_remote_frontend:rx|"
    set staged "${rx}atlas_ne2000_bulk_stage_cdc_frontend:staged|atlas_ne2000_bulk_stage_cdc:staging|atlas_ne2000_cdc_mailbox:mailbox_inst|"
    set control "${rx}atlas_ne2000_bulk_launch_cdc:control|atlas_ne2000_cdc_mailbox:mailbox_inst|"
    set tx "${core}atlas_ne2000_bulk_tx_cdc:tx|atlas_ne2000_cdc_mailbox:mailbox_inst|"
    set expected_reset_sources {}
    foreach mb [list $staged $control $tx] {
        lappend expected_reset_sources [format {%sh_reset_release[1]} $mb] [format {%sd_reset_release[1]} $mb]
    }
    lappend expected_reset_sources [format {%sh_release[1]} $grant] [format {%sd_release[1]} $grant]
    if {[atlas_ne2000_intersection $scalar_from $reset_names] ne [lsort $expected_reset_sources]} {
        error "NE2000 unexpected reset/source overlap"
    }
    foreach {lhs rhs} {scalar_from scalar_to scalar_from stage2 scalar_from bank_from scalar_from bank_to scalar_to stage2 scalar_to reset_names scalar_to bank_from scalar_to bank_to stage2 reset_names stage2 bank_from stage2 bank_to reset_names bank_from reset_names bank_to} {
        if {[llength [atlas_ne2000_intersection [set $lhs] [set $rhs]]]} {
            error "NE2000 unauthorized crossing role alias: $lhs / $rhs"
        }
    }
    # One complete audited preflight; emit only first-stage scalar cuts
    # and all nine receiving-clock data budgets. No reset or clock-group
    # exception. Any application error requires discarding the STA session.
    atlas_ne2000_emit_candidate $controls $bundles
    puts "NE2000 authorized candidate: 28 scalar controls, 2391 bits in nine banks, 20 reset chains; host [dict get $a host_period], NIC [dict get $a nic_period] ns"
}

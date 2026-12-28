# REVIEW ONLY, optional retained three-clock profile.
# No board QSF includes this file. Exact names are a candidate:
# any optimizer renaming/merging requires explicit post-fit review.
# Keep raw HPS reset, captured/synchronized loss, recovery/removal
# and ordinary mask paths visible; do not blanket-cut any reset.
source [file join [file dirname [info script]] atlas_ne2000_three_clock_candidate.tcl]

proc atlas_ne2000_retained_constraints {prefix host_clock nic_clock admin_clock} {
    if {[llength [lsort -unique [list $host_clock $nic_clock $admin_clock]]] != 3} {
        error "NE2000 retained profile requires distinct real clock objects"
    }
    if {$prefix ne "" && [string index $prefix end] ne "|"} {
        error "NE2000 hierarchy prefix must end in |"
    }
    foreach clock [list $host_clock $nic_clock $admin_clock] {
        atlas_ne2000_clock_period $clock
    }
    set l "${prefix}atlas_ne2000_hps_loss:reset_source|"
    set o "${prefix}atlas_ne2000_admin_owner:owner|"
    # Assert all new source- and NIC-domain register collections before
    # the nested procedure can apply even its first exception.
    atlas_ne2000_exact_regs [atlas_ne2000_vector_names ${l}reset_hold 2] $nic_clock
    atlas_ne2000_exact_regs [atlas_ne2000_vector_names ${l}reset_sample 2] $nic_clock
    atlas_ne2000_exact_regs [list ${l}loss] $nic_clock
    foreach {base width} [list \
        ${o}view_lifetime 64 ${o}view_generation 64 ${o}last_id 64 \
        ${o}view_state 3 ${o}view_key 195 ${o}view_response 397] {
        atlas_ne2000_exact_regs [atlas_ne2000_vector_names $base $width] $admin_clock
    }
    foreach base [list ${o}view_response_valid ${o}generation_exhausted ${o}identity_fault \
        ${o}offer_armed ${o}retire_armed ${o}fence_q] {
        atlas_ne2000_exact_regs [list $base] $admin_clock
    }
    # Same four complete data bundles and ten first-stage control cuts
    # under the NEW nested NIC prefix. No new false paths on the source
    # capture chain, loss monitor, or retained owner. Source pulse width,
    # recovery/removal, physical placement and MTBF remain required.
    atlas_ne2000_three_clock_constraints "${prefix}atlas_ne2000_three_clock_frontend:nic|" $host_clock $nic_clock $admin_clock
    puts "NE2000 retained candidate: owner and reset source preflight; raw capture and registered reset review still required"
}

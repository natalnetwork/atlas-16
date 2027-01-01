# Candidate targeted physical CDC constraints for exact Document45 R2.
# Source-level ownership proof required for each bundled path. This is not
# a clock-group cut. All pixel-local arithmetic and second sync stages
# remain ordinarily timed; unknown/missing endpoint is a build error.
# A fit-only run may encounter vendor clock-control nodes absent from Map.
# The exact endpoint names and all existing exception bounds are unchanged.
# On unknown topology, record pending proof; strict read_sdc during an
# independent post-Fit review must reject it. Never defer a wrong clock.
proc atlas_d45_missing_clock {n reason} {
    global atlas_d45_strict_clock atlas_d45_clock_deferred
    if {$atlas_d45_strict_clock} {error "Document45 CDC unproved clock $n: $reason"}
    if {![dict exists $atlas_d45_clock_deferred $n]} {
        dict set atlas_d45_clock_deferred $n $reason
        puts "ATLAS16 CLOCK PROOF DEFERRED $n: $reason"
    }
}
proc atlas_d45_check_clock {reg n clock} {
    global atlas_d45_clock_targets atlas_d45_clock_paths
    set ce [get_register_info -clock_edges $reg]
    if {[llength $ce] != 1} {error "Document45 CDC ambiguous clock edge $n"}
    set pin [get_edge_info -src $ce]
    set se [get_node_info -synch_edges $pin]
    if {[llength $se] != 1} {error "Document45 CDC ambiguous clock driver $n"}
    set driver [get_edge_info -src $se]
    set seen {}
    set path {}
    for {set depth 0} {![dict exists $atlas_d45_clock_targets $driver]} {incr depth} {
        if {$depth>=8 || [dict exists $seen $driver]} {error "Document45 CDC clock traversal cycle/depth $n"}
        dict set seen $driver 1
        set type [get_node_info -type $driver]
        set name [get_node_info -name $driver]
        set celltype {}
        catch {set celltype [get_cell_info -wysiwyg_type [get_node_info -cell $driver]]}
        lappend path [list $name $type $celltype]
        # CLKENA0 is the actual identified PLL buffer in the vendor Fit
        # log; a typed global clock-control primitive is also admissible.
        # Plain net nodes are wires, but arbitrary combinational gates
        # are never accepted as a clock buffer. The walk must still
        # terminate at the exact, single generated clock.
        set known [expr {$type eq "net" ||
            ($type in {pin comb} && [regexp -nocase {(^|[|:])(system_pll|native_pixel[.]pll)[|:].*outclk_wire\[0\]~CLKENA0([|:].*)?$} $name]) ||
            ($type in {pin comb} && [regexp -nocase {^(cyclonev_clkctrl|cyclonev_clkena|clkctrl|clock_control)$} $celltype])}]
        if {!$known} {
            atlas_d45_missing_clock $n "unrecognized driver $path"
            return
        }
        set edges [get_node_info -synch_edges $driver]
        if {[llength $edges] != 1} {
            if {[llength $edges]>1} {error "Document45 CDC ambiguous clock buffer $n $path"}
            atlas_d45_missing_clock $n "clock buffer without visible source $path"
            return
        }
        set driver [get_edge_info -src $edges]
    }
    set hits [dict get $atlas_d45_clock_targets $driver]
    if {[llength $hits] != 1} {error "Document45 CDC ambiguous clock $n"}
    if {[lindex $hits 0] ne $clock} {error "Document45 CDC wrong clock $n"}
    if {[llength $path]} {dict set atlas_d45_clock_paths $n $path}
}
proc atlas_d45_select {prefix leaf clock} {
    global atlas_d45_register_names atlas_d45_clock_targets
    set names {}
    set prefix "${prefix}|"
    foreach n $atlas_d45_register_names {
        if {[string first $prefix $n] != 0} {continue}
        set tail [string range $n [string length $prefix] end]
        if {[regexp -- $leaf $tail]} {lappend names $n}
    }
    if {[llength $names] == 0} {error "Document45 CDC missing endpoint $prefix $leaf"}
    set selected [get_registers -nowarn $names]
    set observed {}
    foreach_in_collection reg $selected {
        set n [get_register_info -name $reg]
        lappend observed $n
        atlas_d45_check_clock $reg $n $clock
    }
    if {[lsort -unique $observed] ne [lsort -unique $names] || [llength $observed] != [llength $names]} {
        error "Document45 CDC exact endpoint selection differs $prefix $leaf"
    }
    return $selected
}
proc atlas_d45_controls {prefix source first second src dst} {
    global atlas_d45_cuts
    set a [atlas_d45_select $prefix $source $src]
    set b [atlas_d45_select $prefix $first $dst]
    atlas_d45_select $prefix $second $dst
    lappend atlas_d45_cuts [list $a $b]
}
proc atlas_d45_bundle {prefix source capture src dst per} {
    global atlas_d45_bundles
    set a [atlas_d45_select $prefix $source $src]
    set b [atlas_d45_select $prefix $capture $dst]
    lappend atlas_d45_bundles [list $a $b $per]
}
proc atlas_d45_apply {sys pix} {
    global atlas_d45_register_names atlas_d45_cuts atlas_d45_bundles atlas_d45_clock_targets atlas_d45_strict_clock atlas_d45_clock_deferred atlas_d45_clock_paths
    if {$sys eq $pix} {error "Document45 requires distinct generated clocks"}
    if {![info exists atlas_d45_strict_clock]} {set atlas_d45_strict_clock 0}
    set atlas_d45_clock_deferred {}
    set atlas_d45_clock_paths {}
    set atlas_d45_register_names {}
    foreach_in_collection reg [get_registers *] {
        lappend atlas_d45_register_names [get_register_info -name $reg]
    }
    set atlas_d45_clock_targets {}
    foreach_in_collection c [get_clocks *] {
        foreach_in_collection t [get_clock_info -targets $c] {
            dict lappend atlas_d45_clock_targets $t [get_clock_info -name $c]
        }
    }
    set atlas_d45_cuts {}
    set atlas_d45_bundles {}
    set sp [expr {1000.0/45.0}]
    set pp [expr {1000.0/74.242424}]
    set root {atlas16_top:core}
    set display "$root|atlas_720_shared_display:native_display.path"
    set pipe "$display|atlas_854_pipeline:pipeline"
    set pool "$pipe|atlas_854_line_pool:pool"
    set sprite "$root|atlas_sprite_pipeline:spr_inst"
    # Any physical replication may only append the recognized DUPLICATE
    # suffix. Do not allow arbitrary source/destination names or hierarchy.
    set dup {(~DUPLICATE(_[0-9]+)?)?$}
    foreach p [list "$pipe|atlas_vga_frame_mailbox:frame_mailbox" "$sprite|atlas_vga_frame_mailbox:frames"] {
        atlas_d45_controls $p "^req$dup" "^req_sync\\\[0\\\]$dup" "^req_sync\\\[1\\\]$dup" $pix $sys
        atlas_d45_controls $p "^ack$dup" "^ack_sync\\\[0\\\]$dup" "^ack_sync\\\[1\\\]$dup" $sys $pix
        # Sprite pipeline does not consume overrun; actual fitter prunes it.
        if {$p eq "$pipe|atlas_vga_frame_mailbox:frame_mailbox"} {
            atlas_d45_controls $p "^overrun$dup" "^overrun_sync\\\[0\\\]$dup" "^overrun_sync\\\[1\\\]$dup" $pix $sys
        }
        atlas_d45_bundle $p {^held\[[0-9]+\](~DUPLICATE(_[0-9]+)?)?$} {^received\[[0-9]+\](~DUPLICATE(_[0-9]+)?)?$} $pix $sys $sp
    }
    set p "$pipe|atlas_854_progress:progress"
    atlas_d45_controls $p "^req$dup" "^req_sync\\\[0\\\]$dup" "^req_sync\\\[1\\\]$dup" $pix $sys
    atlas_d45_controls $p "^ack$dup" "^ack_sync\\\[0\\\]$dup" "^ack_sync\\\[1\\\]$dup" $sys $pix
    atlas_d45_bundle $p {^held\[[0-9]+\](~DUPLICATE(_[0-9]+)?)?$} {^progress_(frame|floor)\[[0-9]+\](~DUPLICATE(_[0-9]+)?)?$} $pix $sys $sp
    for {set i 0} {$i<3} {incr i} {
        set p [format {%s|atlas_854_line_slot:slots[%d].slot} $pool $i]
        atlas_d45_controls $p "^req$dup" "^req_sync\\\[0\\\]$dup" "^req_sync\\\[1\\\]$dup" $sys $pix
        atlas_d45_controls $p "^ack$dup" "^ack_sync\\\[0\\\]$dup" "^ack_sync\\\[1\\\]$dup" $pix $sys
        atlas_d45_bundle $p {^held_(base|frame|line)\[[0-9]+\](~DUPLICATE(_[0-9]+)?)?$} {^pixel_(base|frame|line)\[[0-9]+\](~DUPLICATE(_[0-9]+)?)?$} $sys $pix $pp
    }
    set p "$root|atlas_vga_commit:config_mailbox"
    atlas_d45_controls $p "^req$dup" "^req_sync\\\[0\\\]$dup" "^req_sync\\\[1\\\]$dup" $sys $pix
    atlas_d45_controls $p "^ack$dup" "^ack_sync\\\[0\\\]$dup" "^ack_sync\\\[1\\\]$dup" $pix $sys
    atlas_d45_bundle $p {^held\[[0-9]+\](~DUPLICATE(_[0-9]+)?)?$} {^pending\[[0-9]+\](~DUPLICATE(_[0-9]+)?)?$} $sys $pix $pp
    set p "$display|atlas_720_display_select:selector"
    atlas_d45_controls $p "^requested$dup" "^request_sync\\\[0\\\]$dup" "^request_sync\\\[1\\\]$dup" $sys $pix
    atlas_d45_controls $p "^selected$dup" "^ack_sync\\\[0\\\]$dup" "^ack_sync\\\[1\\\]$dup" $pix $sys
    set p "$display|atlas_720_text_mode:text_plane"
    atlas_d45_controls $p "^req_bank$dup" "^req_sync\\\[0\\\]$dup" "^req_sync\\\[1\\\]$dup" $sys $pix
    atlas_d45_controls $p "^front_bank$dup" "^ack_sync\\\[0\\\]$dup" "^ack_sync\\\[1\\\]$dup" $pix $sys
    set p "$sprite|atlas_sprite_cache:cache"
    for {set i 0} {$i<2} {incr i} {
        atlas_d45_controls $p [format {^req_toggle\[%d\]%s} $i $dup] [format {^req1\[%d\]%s} $i $dup] [format {^req2\[%d\]%s} $i $dup] $sys $pix
        atlas_d45_controls $p [format {^ack_toggle\[%d\]%s} $i $dup] [format {^ack1\[%d\]%s} $i $dup] [format {^ack2\[%d\]%s} $i $dup] $pix $sys
        # Cross-clock metadata crosses directly into dedicated pixel
        # registers; active_* and frame comparison remain normally timed.
        atlas_d45_bundle $p [format {^(frame|present|xs|ys|keys|flags)_q\[%d\]\[[0-9]+\]%s} $i $dup] [format {^captured_(frame|present|xs|ys|keys|flags)\[%d\]\[[0-9]+\]%s} $i $dup] $sys $pix $pp
    }
    set p "$root|atlas_irq_vblank:vblank_cross"
    atlas_d45_controls $p "^toggle$dup" "^sync1$dup" "^sync2$dup" $pix $sys
    # Single stable mode/HDMI-ready bit to first synchronizer stage only.
    set a [atlas_d45_select "$root|atlas_mode:mode_select" "^hack_plus$dup" $sys]
    set b [atlas_d45_select $root {^pixel_mode_sync\[0\](~DUPLICATE(_[0-9]+)?)?$} $pix]
    atlas_d45_select $root {^pixel_mode_sync\[1\](~DUPLICATE(_[0-9]+)?)?$} $pix
    lappend atlas_d45_cuts [list $a $b]
    set a [atlas_d45_select {atlas_adv7513_cold_hdmi:video_only.hdmi|atlas_adv7513_cold_policy:policy} "^ready$dup" $sys]
    set p {atlas_native720_hdmi_out:native_output.output_bank}
    set b [atlas_d45_select $p {^hdmi_ready_sync\[0\](~DUPLICATE(_[0-9]+)?)?$} $pix]
    atlas_d45_select $p {^hdmi_ready_sync\[1\](~DUPLICATE(_[0-9]+)?)?$} $pix
    lappend atlas_d45_cuts [list $a $b]
    # Raw assertion to the two asynchronous reset conditioners only.
    # Their local release/pipeline, downstream resets and pulse width
    # remain independently timed and qualified; no broad reset cut.
    set a [atlas_d45_select {atlas_file_document_hps:hps_sys|atlas_hps_avalon_agent_pointer:extended_mailbox|atlas_hps_avalon_agent:implementation} {^saved_addr\[4\](~DUPLICATE(_[0-9]+)?)?$} $sys]
    set b [atlas_d45_select $root {^external_720p\.reset_pipe\[[01]\](~DUPLICATE(_[0-9]+)?)?$} $pix]
    lappend atlas_d45_cuts [list $a $b]
    set a [atlas_d45_select {atlas_board_key_reset:board_key} {^hold\[2\](~DUPLICATE(_[0-9]+)?)?$} $sys]
    set b [atlas_d45_select $p {^pixel_reset_pipe\[[01]\](~DUPLICATE(_[0-9]+)?)?$} $pix]
    lappend atlas_d45_cuts [list $a $b]
    # R5 physical recovery report revealed two more source registers
    # (including Fitter-created duplicates) EVIDENCED driving only the
    # asynchronous assertion of the two existing reset conditioners.
    # No reset distribution, pixel-local release, or other path is cut.
    set a [atlas_d45_select {atlas_file_document_hps:hps_sys|atlas_hps_avalon_agent_pointer:extended_mailbox|atlas_hps_avalon_agent:implementation} {^saved_data\[6\](~DUPLICATE(_[0-9]+)?)?$} $sys]
    set b [atlas_d45_select $root {^external_720p\.reset_pipe\[[01]\](~DUPLICATE(_[0-9]+)?)?$} $pix]
    lappend atlas_d45_cuts [list $a $b]
    set a [atlas_d45_select {atlas_pixel_pll_guard:native_pixel.qualify} {^lock_sync\[1\](~DUPLICATE(_[0-9]+)?)?$} $sys]
    set b [atlas_d45_select $p {^pixel_reset_pipe\[[01]\](~DUPLICATE(_[0-9]+)?)?$} $pix]
    lappend atlas_d45_cuts [list $a $b]
    # Fit is diagnostic only. Strict independent review is mandatory.
    puts "ATLAS16 CLOCK PROOF deferred=[dict size $atlas_d45_clock_deferred] buffered=[dict size $atlas_d45_clock_paths]"
    # Apply only after all endpoint identities and all available clock claims pass.
    foreach pair $atlas_d45_cuts {
        lassign $pair a b
        set_false_path -from $a -to $b
    }
    foreach bundle $atlas_d45_bundles {
        lassign $bundle a b per
        # Deterministic physical budget: data must settle well before
        # the request can pass two receiving clock stages. Same method
        # as the independently reviewed NE2000 bundled path candidate.
        set_max_delay -from $a -to $b [expr {0.5*$per}]
        set_min_delay -from $a -to $b [expr {-1.0*$per}]
        set_max_skew -from $a -to $b [expr {0.25*$per}]
    }
    puts "ATLAS16 Document45 targeted CDC [llength $atlas_d45_cuts] controls/reset paths and [llength $atlas_d45_bundles] bounded bundle groups"
}

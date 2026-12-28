# Test only the Tcl selection/control flow with recorded vendor node names.
# Not a timing engine and never included in the synthesis package.
set mode [lindex $argv 0]
set sdc [lindex $argv 1]
set vco {pll|atlas_text_pixel_pll_inst|altera_pll_i|general[0].gpll~FRACTIONAL_PLL|vcoph[0]}
set pixel {pll|atlas_text_pixel_pll_inst|altera_pll_i|general[0].gpll~PLL_OUTPUT_COUNTER|divclk}
set names [list sys_clk $vco $pixel]
set registers [list {hdmi_ready_sync[0]} {atlas_text720_diag_core:core|atlas_854_text_mode:text_plane|req_sync[0]} {atlas_text720_diag_core:core|atlas_854_text_mode:text_plane|ack_sync[0]} {front_valid_sync[0]} {sys_qualified[3]} {pixel_reset_pipe[0]} {pixel_reset_pipe[1]}]
set exceptions {}
set outputs {}
proc get_ports {pattern} {
    if {[llength $pattern]==4} {
        set l {HDMI_TX_HS HDMI_TX_VS HDMI_TX_DE}
        for {set i 0} {$i<24} {incr i} {lappend l "HDMI_TX_D\[$i\]"}
        return $l
    }
    return [list $pattern]
}
proc create_clock {args} {}
proc derive_pll_clocks {} {}
proc get_clocks {pattern} {
    global names mode pixel
    if {$pattern eq "*PLL_OUTPUT_COUNTER|divclk"} {
        if {$mode eq "no_pll"} {return {}}
        if {$mode eq "two_pll"} {return [list $pixel other]}
    }
    set r {}
    foreach n [concat $names hdmi_fwd] {
        if {$n eq $pattern || [string match $pattern $n]} {lappend r $n}
    }
    return $r
}
proc get_collection_size {collection} {return [llength $collection]}
proc foreach_in_collection {var collection body} {uplevel 1 [list foreach $var $collection $body]}
proc get_clock_info {flag candidate} {
    global mode pixel
    if {$candidate ne $pixel} {error "wrong clock selected"}
    switch -- $flag {
        -period {if {$mode eq "bad_period"} {return 13.5};return 13.469387755}
        -waveform {if {$mode eq "bad_phase"} {return {0.5 7.234}};return {0 6.734693877}}
        -targets {return [list $pixel]}
        -name {return $pixel}
        default {error "unknown clock info"}
    }
}
proc create_generated_clock {args} {
    if {[lsearch -exact $args -invert]<0} {error "missing inversion"}
}
proc set_output_delay {args} {global outputs;lappend outputs $args}
proc derive_clock_uncertainty {} {}
proc get_registers {name} {
    global mode registers
    if {$name eq {hdmi_ready_sync[0]}} {
        if {$mode eq "no_reg"} {return {}}
        if {$mode eq "duplicate_reg"} {return [list $name copy]}
    }
    if {[lsearch -exact $registers $name]<0} {error "unexpected register: $name"}
    return [list $name]
}
proc set_false_path {args} {global exceptions;lappend exceptions $args}
if {[catch {source $sdc} error]} {
    if {$mode eq "good"} {error $error}
    puts "Rejected $mode: $error"
    exit 0
}
if {$mode ne "good"} {error "accepted invalid $mode"}
if {[llength $exceptions]!=6 || [llength $outputs]!=2} {error "constraint count"}
set destinations {}
foreach path $exceptions {
    if {[llength $path]!=4 || [lindex $path 0] ne "-from" || [lindex $path 2] ne "-to"} {error "nonlocal exception"}
    lappend destinations [lindex [lindex $path 3] 0]
}
if {[lsort $destinations] ne [lsort [lreplace $registers 4 4]]} {error "wrong destinations"}
puts "PASS exact six first-stage/reset selections; both output constraints present"

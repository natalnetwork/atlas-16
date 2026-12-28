# FIT-ONLY 720p60 candidate. Do not waive missing clock or timing errors.
create_clock -name sys_clk -period 20.000 [get_ports CLOCK_50]
derive_pll_clocks
# One actual generated output clock from the real vendor PLL. Deliberately
# reject absent or ambiguous names rather than fabricate an ideal clock.
set candidates [get_clocks {*PLL_OUTPUT_COUNTER|divclk}]
if {[get_collection_size $candidates] != 1} {error "Atlas16 text720 PLL clock missing or ambiguous; inspect report_clocks"}
foreach_in_collection candidate $candidates {
    set pll_period [get_clock_info -period $candidate]
    set pll_waveform [get_clock_info -waveform $candidate]
    set pll_target [get_clock_info -targets $candidate]
    set pll_name [get_clock_info -name $candidate]
}
# Period tolerance 2 ps (~0.011 MHz near 74.25 MHz), not a claim about
# actual generated frequency/PLL jitter; review the reported achieved rate.
if {abs($pll_period - 1000.0/74.25) > 0.002} {error "Atlas16 text720 PLL is not 74.25 MHz"}
if {abs([lindex $pll_waveform 0]) > 0.10 || abs([lindex $pll_waveform 1]-[lindex $pll_waveform 0]-$pll_period/2.0) > 0.10} {error "Atlas16 text720 PLL phase/duty differs from 0 degrees/50 percent"}
if {[get_collection_size $pll_target] != 1} {error "Atlas16 text720 PLL target missing or ambiguous"}
create_generated_clock -name hdmi_fwd -source $pll_target -master_clock $pll_name -divide_by 1 -invert [get_ports HDMI_TX_CLK]
# ADV7513 Rev.B data sheet: setup 1.8 ns, hold 1.3 ns.
# Existing provisional 2 ns PCB skew envelope; verify real board budget.
set hdmi_data [get_ports {HDMI_TX_D[*] HDMI_TX_DE HDMI_TX_HS HDMI_TX_VS}]
if {[get_collection_size $hdmi_data] != 27} {error "Incomplete HDMI data/control pin collection"}
set_output_delay -clock [get_clocks hdmi_fwd] -max 3.8 $hdmi_data
set_output_delay -clock [get_clocks hdmi_fwd] -min -3.3 $hdmi_data
derive_clock_uncertainty
# No blanket clock groups or multicycle exceptions.
# The actual first fit showed only the five interdomain data paths
# entering these four first-stage FFs. The two reset release checks
# terminate at the async assertion of pixel_reset_pipe.
# Exact node selection must succeed; stage-to-stage and HDMI remain timed.
proc atlas_text720_one_reg {name} {
    set selected [get_registers $name]
    if {[get_collection_size $selected] != 1} {error "Atlas16 text720 expected exactly one register: $name"}
    return $selected
}
set sys [get_clocks sys_clk]
set pix [get_clocks $pll_name]
set ready0 [atlas_text720_one_reg {hdmi_ready_sync[0]}]
set request0 [atlas_text720_one_reg {atlas_text720_diag_core:core|atlas_720_text_mode:text_plane|req_sync[0]}]
set ack0 [atlas_text720_one_reg {atlas_text720_diag_core:core|atlas_720_text_mode:text_plane|ack_sync[0]}]
set front0 [atlas_text720_one_reg {front_valid_sync[0]}]
set q3 [atlas_text720_one_reg {sys_qualified[3]}]
set reset0 [atlas_text720_one_reg {pixel_reset_pipe[0]}]
set reset1 [atlas_text720_one_reg {pixel_reset_pipe[1]}]
set_false_path -from $sys -to $ready0
set_false_path -from $sys -to $request0
set_false_path -from $pix -to $ack0
set_false_path -from $pix -to $front0
# Source drives only the asynchronous preset of this reset-release chain.
# Recovery/removal of downstream reset remains clock-timed.
set_false_path -from $q3 -to $reset0
set_false_path -from $q3 -to $reset1
# Review the actual reset, synchronizer, memory and HDMI timing paths,
# PVT corners, recovery/removal, pulse width, ignored assignments,
# and unconstrained external KEY0/I2C/indicators. Fit is not board proof.

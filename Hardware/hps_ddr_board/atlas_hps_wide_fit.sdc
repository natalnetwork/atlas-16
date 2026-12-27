# REVIEW-ONLY 720x480 timing intent. No programming approval.
# Derive the actual Cyclone V PLL clock; do NOT substitute an ideal source.
create_clock -name sys_clk -period 20.000 [get_ports CLOCK_50]
derive_pll_clocks
# The fitted PLL hierarchy is tool-dependent. Require exactly one derived
# clock from wide_pixel.pll and one target; reject missing/ambiguous clocks.
set candidates [get_clocks {*wide_pixel*pll*}]
if {[get_collection_size $candidates] != 1} {error "Atlas16 wide PLL clock missing or ambiguous; inspect report_clocks"}
foreach_in_collection candidate $candidates {
    set pll_period [get_clock_info -period $candidate]
    set pll_waveform [get_clock_info -waveform $candidate]
    set pll_target [get_clock_info -targets $candidate]
    set pll_name [get_clock_info -name $candidate]
}
if {abs($pll_period - 1000.0/27.0) > 0.010} {error "Atlas16 wide PLL is not 27 MHz"}
if {abs([lindex $pll_waveform 0]) > 0.10 || abs([lindex $pll_waveform 1]-[lindex $pll_waveform 0]-$pll_period/2.0) > 0.10} {error "Atlas16 wide PLL phase/duty differs from 0 degrees/50 percent"}
if {[get_collection_size $pll_target] != 1} {error "Atlas16 PLL target missing or ambiguous"}
# Forwarded clock is inverted in board RTL, not an unrelated virtual clock.
create_generated_clock -name hdmi_fwd -source $pll_target -master_clock $pll_name -divide_by 1 -invert [get_ports HDMI_TX_CLK]
# ADV7513 Rev B: setup 1.8ns + provisional 2ns board skew,
# hold 1.3ns + provisional 2ns board skew.
set hdmi_data [get_ports {HDMI_TX_D[*] HDMI_TX_DE HDMI_TX_HS HDMI_TX_VS}]
if {[get_collection_size $hdmi_data] != 27} {error "Incomplete HDMI data pin collection"}
set_output_delay -clock [get_clocks hdmi_fwd] -max 3.8 $hdmi_data
set_output_delay -clock [get_clocks hdmi_fwd] -min -3.3 $hdmi_data
derive_clock_uncertainty
# 50 and 27 MHz derive from one reference, but cross-domain data must
# satisfy the real CDC contracts. No broad exceptions. Review exact fitted
# synchronizers, bundles, recovery/removal, DDR timing and every PVT corner.
# This may initially report negative cross-domain slack; never waive it
# simply to obtain a green result. AV is intentionally not enabled.

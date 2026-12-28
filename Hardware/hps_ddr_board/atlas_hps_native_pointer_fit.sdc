# REVIEW-ONLY: native 720p + 48kHz HDMI AV. Real TimeQuest evidence required.
create_clock -name sys_clk -period 20.000 [get_ports CLOCK_50]
derive_pll_clocks
# Scope both clocks to their respective FPGA PLL instances. HPS clocks
# are not substitutes. Check real fitted clock identity and waveform.
proc atlas_native_pll {pattern mhz tolerance} {
    set candidates [get_clocks $pattern]
    if {[get_collection_size $candidates] != 1} {error "Atlas16 missing/ambiguous PLL: $pattern"}
    foreach_in_collection candidate $candidates {
        set period [get_clock_info -period $candidate]
        set waveform [get_clock_info -waveform $candidate]
        set target [get_clock_info -targets $candidate]
        set name [get_clock_info -name $candidate]
    }
    if {abs($period - 1000.0/$mhz) > $tolerance} {error "Atlas16 unexpected PLL frequency: $name"}
    if {abs([lindex $waveform 0]) > 0.10 || abs([lindex $waveform 1]-[lindex $waveform 0]-$period/2.0) > 0.10} {error "Atlas16 PLL phase/duty mismatch: $name"}
    if {[get_collection_size $target] != 1} {error "Atlas16 PLL target missing/ambiguous: $name"}
    return [list $name $target]
}
lassign [atlas_native_pll {*native_pixel*PLL_OUTPUT_COUNTER|divclk} 74.25 0.002] pix_name pix_target
# Small PLL frequency tolerance for 48kHz nominal PCM; report actual
# MCLK and resulting sample rate. Do not substitute a logic clock.
lassign [atlas_native_pll {*av*PLL_OUTPUT_COUNTER|divclk} 12.288 0.050] aud_name aud_target
if {$pix_name eq $aud_name} {error "Atlas16 video/audio PLL clocks aliased"}
create_generated_clock -name hdmi_fwd -source $pix_target -master_clock $pix_name -divide_by 1 -invert [get_ports HDMI_TX_CLK]
set hdmi_data [get_ports {HDMI_TX_D[*] HDMI_TX_DE HDMI_TX_HS HDMI_TX_VS}]
if {[get_collection_size $hdmi_data] != 27} {error "Incomplete HDMI video port collection"}
# ADV7513 Rev B p.3: 1.8ns setup, 1.3ns hold, provisional +/-2ns PCB skew.
set_output_delay -clock [get_clocks hdmi_fwd] -max 3.8 $hdmi_data
set_output_delay -clock [get_clocks hdmi_fwd] -min -3.3 $hdmi_data
create_generated_clock -name hdmi_audio_mclk -source $aud_target -master_clock $aud_name -divide_by 1 [get_ports HDMI_MCLK]
# RTL I2S serializer: reset divider=0/BCLK=0, nominal first rising
# BCLK on second MCLK rising edge, falling on fourth. Data/LR change
# on falling BCLK only. Clock-enable and reset-phase paths must be
# reviewed in actual STA; keep conservative MCLK analysis, no waiver.
create_generated_clock -name hdmi_audio_sclk -source $aud_target -master_clock $aud_name -edges {3 7 11} [get_ports HDMI_SCLK]
set audio_data [get_ports {HDMI_I2S0 HDMI_LRCLK}]
if {[get_collection_size $audio_data] != 2} {error "Incomplete HDMI audio data port collection"}
# ADV7513 Rev B p.4: 2ns setup, 2ns hold for I2S and LRCLK.
# Provisional +/-2ns board skew envelope, to be verified on hardware.
set_output_delay -clock [get_clocks hdmi_audio_sclk] -max 4.0 $audio_data
set_output_delay -clock [get_clocks hdmi_audio_sclk] -min -4.0 $audio_data
derive_clock_uncertainty
# First full native fit: no broad groups, false paths or multicycle rules.
# Enumerate actual fitted CDC synchronizers and reset recovery endpoints,
# then constrain only the reviewed first-stage endpoints/bundle contracts.
# Report all corners, DDR, IO, clocks, unconstrained paths and ignored
# assignments. Negative slack or an ambiguous clock blocks programming.

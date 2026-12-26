# REVIEW-ONLY full board video-first timing intent. No programming approval.
# Full wrapper opts into the diagnostic falling-edge pixel clock phase.
# Preliminary timing intent only. Physical test MUST wait for reviewed timing.
create_clock -name sys_clk -period 20.000 [get_ports CLOCK_50]
# Board oscillator and generated pixel clock. No blanket asynchronous clock
# groups or false-path to HDMI. Check fitted hierarchy and TimeQuest reports.
# HF3: the diagnostic divider toggles on the actual falling edge of clk_50.
# Specify first rise, fall, next rise from reference edges 2,4,6. No
# timing exceptions: both directions retain a real 10ns half-cycle budget.
create_generated_clock -name clk_25 -source [get_ports CLOCK_50] -edges {2 4 6} [get_registers {*clkgen|clk_div}]
# Forwarded HDMI pixel clock is inverted from the divider register.
create_generated_clock -name hdmi_fwd -source [get_registers {*clkgen|clk_div}] -divide_by 1 -invert [get_ports HDMI_TX_CLK]
# ADV7513 Rev B table 1: tVSU 1.8ns / tVHLD 1.3ns.
# Provisional external PCB clock/data skew envelope +/-2ns; still
# validate board-level budget and programmed internal clock phase.
set hdmi_data [get_ports {HDMI_TX_D[*] HDMI_TX_DE HDMI_TX_HS HDMI_TX_VS}]
set_output_delay -clock [get_clocks hdmi_fwd] -max 3.8 $hdmi_data
set_output_delay -clock [get_clocks hdmi_fwd] -min -3.3 $hdmi_data
# Switches and KEY are asynchronous, I2C is a slow open-drain bus
# with input synchronizers, LEDs are indicators. No blanket false
# paths. Remaining external/asynchronous constraints need review.
# This is a diagnostic timing profile, not a board timing signoff.

# UART/MIDI inputs are asynchronous, GPIO0 high-Z, audio pins idle.
# Review exact synchronizer endpoints, reset paths, HPS peripheral
# timing/ignored assignments and all actual PVT reports after fit.
# AV profile with a real PLL requires a separate generated-clock and
# source-synchronous I2S output delay review; it is disabled here.

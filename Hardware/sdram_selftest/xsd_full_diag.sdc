# Preliminary timing intent only. Physical test MUST wait for reviewed timing.
create_clock -name sys_clk -period 20.000 [get_ports CLOCK_50]
create_generated_clock -name sdram_clk -source [get_ports CLOCK_50] -divide_by 1 [get_ports SDRAM_CLK]
# AS4C32M16SB-7 worst tAC=5.4 ns, tIS=1.5 ns, tIH=0.8 ns.
# Trial external clock/data path budget (including return delay) +/-2 ns (NOT measured).
# This provisional envelope must be validated against routing/board geometry
# and fitted IO (including bidirectional OE/turnaround) before running.
set xsdo [get_ports {SDRAM_A[*] SDRAM_BA[*] SDRAM_CS1 SDRAM_nRAS SDRAM_nCAS SDRAM_nWE SDRAM_DQ[*]}]
set xsdi [get_ports {SDRAM_DQ[*]}]
set_output_delay -clock [get_clocks sdram_clk] -max 3.5 $xsdo
set_output_delay -clock [get_clocks sdram_clk] -min -2.8 $xsdo
set_input_delay -clock [get_clocks sdram_clk] -max 7.4 $xsdi
set_input_delay -clock [get_clocks sdram_clk] -min -2.0 $xsdi
# No blanket false-path to I/O or synchronous logic.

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

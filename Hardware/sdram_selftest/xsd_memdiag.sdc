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

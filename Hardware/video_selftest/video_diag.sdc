# Board oscillator and generated pixel clock. No blanket asynchronous clock
# groups or false-path to HDMI. Check fitted hierarchy and TimeQuest reports.
create_clock -name clk_50 -period 20.000 [get_ports CLOCK_50]
create_generated_clock -name clk_25 -source [get_ports CLOCK_50] -divide_by 2 [get_registers {*clkgen|clk_div}]
# Button/switch/I2C port timing and ADV7513 output delay constraints still
# require board-specific review. This diagnostic is not a timing signoff.

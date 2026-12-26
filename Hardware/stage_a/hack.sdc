# =============================================================================
# atlas16_a.sdc — Timing Constraints für Atlas 16, Stufe A
# Plattform: Terasic DE10-Nano (Intel Cyclone V 5CSEBA6U23I7)
# =============================================================================

# Systemtakt: 50 MHz (DE10-Nano CLOCK_50, PIN_V11)
create_clock -name clk_50 -period 20.0 [get_ports CLOCK_50]

# Pixeltakt: 25 MHz (abgeleitet per clk_div Flip-Flop aus clk_50)
# Hinweis: Für stabilen Betrieb eine PLL verwenden (TODO Stufe A+)
create_generated_clock \
    -name clk_25 \
    -source [get_ports CLOCK_50] \
    -divide_by 2 \
    [get_registers {*clkgen|clk_div}]

# Beide Takte sind vom selben 50-MHz-Takt abgeleitet und phasenbezogen.
# Keine pauschale asynchrone Ausnahme; reale Zeitpfade prüfen.
# Hierarchisches Registerziel nach Quartus-Fit/TimeQuest verifizieren.

# I/O-Delay: unkritisch für diese Verifikationsstufe
# HDMI-Ausgänge sind über mehrere Takte stabil
set_false_path -from [get_ports {KEY[*]}]
set_false_path -to   [get_ports {HDMI_TX_*}]

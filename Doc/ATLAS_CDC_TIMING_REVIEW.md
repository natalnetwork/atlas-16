# Clock-domain and external timing review (R2 actual fitted reference)

The physical setup timing repair and the clock-domain review are separate
gates. The first actual Fitter report was successful; neither that fact,
nor a new positive setup slack, establishes physical CDC correctness.

The read-only inventory tool resolves each reported ignored attribute to
the exact source declaration. Its input is the accepted R2 Map and
Fitter report set, the exact source kit and the locally generated Qsys
source tree. All sources are checked against the previously accepted
SHA-256 manifests. It rejects duplicate or changed warning locations,
unsafe paths, changed source bytes, and inconsistent setup/hold lists.
No output of the tool authorizes any timing exception.

## Actual R2 unresolved clocks and ports

| Category | Inputs | Outputs | Clocks |
|---|---:|---:|---:|
| Hard HPS peripheral interfaces | 27 | 30 | 3 |
| Dedicated vendor JTAG | 2 | 1 | 0 |
| FPGA UART/MIDI asynchronous inputs | 2 | 0 | 0 |
| UART registered serial output | 0 | 1 | 0 |
| HDMI open-drain I2C | 2 | 2 | 0 |
| Mode switch | 1 | 0 | 0 |
| Reset | 1 | 0 | 0 |
| LED indicators | 0 | 5 | 0 |
| **Total** | **35** | **39** | **3** |

The three unconstrained clock targets are HPS_I2C0_SCLK, HPS_I2C1_SCLK
and HPS_USB_CLKOUT. HPS peripheral I/O requires independent pin,
hard-IP and board timing verification; a prefix alone is not proof of
safety. The DDR-specific margin tables are separate from these ports.
Names outside the exact pin contract remain unclassified, not exempt.

The FPGA serial receiver in `Hardware/atlas_midi_rx.sv` samples the
asynchronous input using `rx1` and `rx2`; `uart.sv` shares that receiver.
The HDMI diagnostic I2C block samples SCL and SDA through separate
two-stage registers; `atlas_mode.sv` samples its switch twice and holds
CPU reset while the operating mode is selected. External KEY reset
assertion/release must be followed through the generated HPS reset
controller and native reset trees; the raw port is partially constrained
and cannot simply be declared irrelevant. These are source observations,
not proof of physical placement, recovery/removal or metastability MTBF.

## Synchronizer warnings and physical admission work

Quartus reported 35 ignored declarations marked `async_reg`, including
five in generated Qsys copies of Atlas-owned sources and 30 in Atlas
RTL. Some declarations belong to unused generate branches or a later
PLL/audio profile; a declaration warning does not prove a particular
fitted register exists. The automatic analyzer found 1,106 candidate
chains, shortest two registers, but no specified synchronizers in the
fast models; design-wide MTBF was not reported. Slow models did not
meet timing. Therefore, exact fitted active register chains and fanout
must be reviewed before assigning Quartus-specific synchronizer
identification.

Primary vendor references:

- [Metastability analysis (Quartus)](https://resources.altera.com/quartushelp/19.4/mapIdTopics/sth1413172172690.htm)
- [CDC-50001: asynchronous single-bit transfer](https://resources.altera.com/quartushelp/21.3/da_rules/cdc_50001.htm)
- [Quartus Verilog synthesis attributes](https://resources.altera.com/quartushelp/23.4/hdl/vlog/vlog_file_dir_attribute.htm)
- [report_metastability command](https://resources.altera.com/quartushelp/current/tafs/tafs/tcl_pkg_sta_ver_1.0_cmd_report_metastability.htm)

Next: compare actual R1 fitted instance inventory, verify each candidate
chain's first and later stages, fanout, clock ownership and reset
release. Use exact endpoint selections and vendor-supported
synchronizer identification only for independently verified chains.
Never use a wildcard blanket false path to make timing pass; retain
related-clock HDMI constraints and all DDR margin checks. For truly
external asynchronous inputs, only a fully reviewed first-stage
constraint may be considered, with the remaining chain timing and
protocol verified. Keep external HPS periphery, physical DDR,
720p/audio profile and filesystem commissioning independent.

## TimingFix R1 actual follow-up

R1 preserved the three unconstrained clock targets and 35 input/39 output
port counts. The old setup violations were reduced, but the new worst
setup remained negative (−0.928 ns). A separate read-only diagnostic
package generator, `Tools/package_atlas_afsm_cdc_details.py`, is now ready
to bind to the exact subsequently accepted fitted-project evidence. It
collects the full unconstrained path list, setup/hold clock transfer
tables, per-corner metastability reports, and actual fitted register
names/automatically identified synchronizer stages. It runs only
TimeQuest against the unchanged fitted database and cannot modify
constraints or program the FPGA. This enables specific stage-by-stage
review without assuming the source declaration survived fitting.

Vendor references for the diagnostics: [report_ucp](https://resources.altera.com/quartushelp/25.3.1/tafs/tafs/tcl_pkg_sta_ver_1.0_cmd_report_ucp.htm),
[report_clock_transfers](https://resources.altera.com/quartushelp/21.4/tafs/tafs/tcl_pkg_sta_ver_1.0_cmd_report_clock_transfers.htm),
[get_register_info](https://resources.altera.com/quartushelp/25.3/tafs/tafs/tcl_pkg_sta_ver_1.0_cmd_get_register_info.htm).
The generator and shell/Tcl syntax were verified against actual R1
source/report binding; execution on the vendor database remains open.

## TimingFix R2 actual follow-up

R2 completed all tool stages but setup remains negative (hot -1.354 ns,
cold -1.314 ns); hold +0.076 ns. The three unconstrained clock targets
and 35 input/39 output ports remain unchanged. Targeted reports now
identify a path from the HPS Avalon agent saved_data through DDR
revoke/hold and the native file read/ALU/write data cone. The R3 source
candidate separates pure file-write data from memory read data without
changing the actual live-access checks. The independent physical
clock-domain review remains open, regardless of the next setup result.

## TimingFix R3 actual follow-up

R3 setup improved to -0.579 ns cold/-0.612 ns hot; worst hold +0.076 ns.
TNS improved to -71.789/-91.941 ns. Clock/port counts remain 3/35/39;
unconstrained path counts 19,768 in and 327 out. All 80 same-domain
worst paths at each slow corner now reach the sector `cpu_seen` bitmap
from the HPS mailbox via revoke/hold and the CPU read ALU. R4 uses
just the registered staging index and its own distinct MMIO write
strobe for the bitmap; all actual RAM/authorization remains unchanged.
Neither the next fitted setup result nor the CDC reports alone authorize
board access. Exact active fitted paths and the vendor-specific
clock/reset and driver contracts still need independent review.

## R8 hard HPS peripheral board pin reconciliation

Using the exact R8 fitted pin table, the full R8 CDC path inventory and
Terasic DE10-Nano User Manual dated 9 August 2023 (sections 3.7.2–3.7.8,
tables 3-15, 3-17, 3-19 through 3-22), all 41 distinct hard peripheral
ports appearing in the open-path inventory match the board's physical
pin and 3.3-V LVTTL voltage class. This is independent of the prior
172-pin expected manifest comparison. The path group totals are:

| HPS hard interface | Input | Output | Board ownership |
|---|---:|---:|---|
| Ethernet | 7 | 9 | KSZ9031RN RGMII PHY |
| SD | 45 | 86 | HPS MicroSD controller/socket |
| USB | 23 | 30 | HPS ULPI PHY |
| I2C0 | 1 | 2 | ADXL345 accelerometer |
| I2C1 | 1 | 2 | LTC expansion header |
| SPI | 1 | 3 | LTC expansion header |
| UART | 1 | 1 | FT232R serial bridge |
| Total | 79 | 133 | Hard HPS hierarchy (no unexpected FPGA endpoint) |

HPS_I2C0_SCLK (C18) and HPS_I2C1_SCLK (K18) are bidirectional hard I2C
clock pins; HPS_USB_CLKOUT (G4) is a PHY-sourced input, identified as a
60 MHz reference clock in the board manual. None is an unconstrained
Atlas fabric CPU clock. Do not invent FPGA I/O delays, blanket false
paths, or alter the HPS hard peripheral pad settings based solely on
these names. The actual generated HPS handoff/boot pinmux, PHY/reset,
peripheral-specific electrical timing and Linux driver validation are
still needed before that board peripheral may be used. The Fitter's
missing drive strength/slew warnings for HPS pads are retained as open
review observations; HPS DDR interface's 32 margin checks are separate.
No physical access permission changes. The independent Python audit
rejects six mutations (pin, voltage, direction, extra clock, unexpected
FPGA endpoint, missing path) using the actual R8 evidence.

## R8 vendor Qsys handoff source audit

The owner-provided original generated Qsys archive has been read-only
reviewed against every one of the 133 QSYS-SHA256SUMS in the exact R8
fit kit. All match, allowing independent configuration and generated
constraint inspection without executing any vendor Tcl or redistributing
vendor source. The instantiated hard HPS 25.1 configuration selects
EMAC1 RGMII, USB1 SDR, SDIO four-bit data, UART0 without flow control,
I2C0/1 and SPIM1 single slave select at HPS I/O Set 0; no loaned HPS I/O.
H2F, lightweight H2F, F2H and F2H SDRAM0 interface clocks are configured
at 50 MHz, memory clock at 400 MHz. These are configuration values,
not measured clocks or boot pinmux evidence.

The generated vendor border SDC has 72 HPS-specific peripheral port
exceptions (15 EMAC, 20 USB, 11 SDIO, two UART, four each I2C and SPI,
12 GPIO) with one exact hard port at either endpoint. Its generated
FPGA-interface SDC targets 93 hard F2SDRAM interface registers; separate
generated reset-controller constraints target two reset pins. These are
unchanged vendor-generated constraints; no new Atlas exception added
or missing HPS timings waived. The generated top has three reset
controllers running on the exported interface clock, with deassert
synchronization, configured depth two and minimum assertion three;
board input reset and HPS bridge reset feed their appropriate branches,
one combines both. These vendor source observations explain the two
uncomputed generated HPS reset chains in the actual R8 CDC report;
they do not create an MTBF claim or imply physical reset acceptance.
Independent live boot/pinmux, board peripheral timing and privilege
verification remain necessary. Script rejects six changed configuration/
SDC/reset variants; exact 133-file manifest gate is mandatory.

# R7 remaining timing coverage: hard HPS I/O and FPGA edge interfaces

Actual canonical R7 coverage (202 report operations). This is an
inventory, not a timing exception, physical release or a driver.
The independent checker verifies underlying evidence identity, exact
generated source, directions, destinations and counts. Six malformed
inputs were rejected.

## Vendor-generated constraints

72 of the 74 ignored SDC directives originate in the generated
HPS I/O border file. All 72 point to exact old generated port names:
the top-level instance connects them to 48 differently named HPS
board ports. Every source name, line number and from/to direction
matches the actual ignored report. There are 14 EMAC, 12 USB,
6 SDIO, 6 GPIO, 4 SPI, 2 UART, 2 I2C0 and 2 I2C1 distinct aliases.
The remaining two ignored directives refer to internal DDR clock
selectors at lines 551 and 552 of the vendor DDR SDC.

No replacement false path was applied. The HPS paths in the actual
unconstrained report terminate in the hard HPS I/O hierarchy or another
HPS port, not FPGA application logic. Vendor hard peripheral timing
and the two DDR internal exceptions still need their own review.

| Unconstrained inventory | HPS | FPGA | reserved JTAG | Total |
|---|---:|---:|---:|---:|
| Input ports | 27 | 6 | 2 | 35 |
| Input paths | 79 | 10 | 45 | 134 |
| Output ports | 30 | 8 | 1 | 39 |
| Output paths | 133 | 230 | 5 | 368 |

All three unconstrained clocks are HPS I2C0 SCLK, I2C1 SCLK and USB
CLKOUT. The ten external FPGA input paths are exact: MIDI and UART
to separate rx1 registers, HDMI I2C SCL and SDA each to two first
synchronizer registers, KEY0 to the three board-reset conditioner
preset paths, and SW0 to dip_sync[0]. The 230 output paths are
UART TX 59, HDMI I2C SCL 17, SDA 45, LED0 1, LED1 50, LED2 52, LED3
4 and LED4 2. These are different interface classes; they must not
be treated as one asynchronous wildcard. UART/MIDI divisors are
parameterized by the actual 45 MHz system clock in the issued RTL.
The external asynchronous inputs and open-drain/status outputs
require specific boundary and protocol treatment; reserved JTAG is
a separate vendor scope.

## Actual metastability report

All 26 intended first-stage CDC control endpoints are found in each
of the four actual reports. Each is listed as included and greater
than one billion years for both worst-case and typical MTBF.
This is a statistical model estimate, not a guarantee.

| model | calculated intended controls | not calculated | minimum settling (ns) |
|---|---:|---:|---:|
| slow cold | 26 | 6 | 12.016 |
| slow hot | 26 | 6 | 12.091 |
| fast cold | 26 | 6 | 12.821 |
| fast hot | 26 | 6 | 12.791 |

The same six uncalculated chains are the two pixel reset conditioners,
SW0 DIP synchronization, KEY0 board reset and two generated HPS
reset synchronizers. They remain distinct review items. Positive
reset removal and ordinary control-chain MTBF do not imply closure
of that remaining scope.

Reproduction (exact R7 fit and canonical details, no device access):
```sh
python Tools/atlas_document45_r7_hps_io_audit.py fit.tar.gz kit.zip details.tar.gz detailkit.zip
```

# AtlasOS target: native 1280 × 720 RGB332, 16:9

## Decision and scope

The target for the AtlasOS desktop is the genuine 1280×720 logical
framebuffer (not upscaled 640×360), still 8-bit RGB332, on the 16-bit
Hack+ machine. Keep working 512×256 Classic, 640×480 physical legacy
output and 720×480 experimental color profile intact. The issued
M3w2 Quartus candidate is not changed by the following experiment.
720p60 is a design target, not a feature or physical release today.

The ADV7513 supports a 165 MHz input and 720p is within its nominal
range; the FPGA still must produce the new clock, raster, pin timing
and valid HDMI signalling. References:
[AMD/Xilinx typical video formats](https://docs.amd.com/r/en-US/ug934_axi_videoIP/Typical-Video-Formats),
[AMD/Xilinx XAPP1014 video format timings](https://docs.amd.com/api/khub/documents/SXRSvHFNxfdzpufcXyWw2w/content),
[Analog Devices ADV7513 data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/adv7513.pdf).

| Quantity (RGB332) | 720×480 ~59.94 Hz | 1280×720 60 Hz | 1280×720 30 Hz |
|---|---:|---:|---:|
| pixel clock | 27 MHz | 74.25 MHz | 74.25 MHz |
| total raster | 858 × 525 | 1650 × 750 | 3300 × 750 |
| framebuffer bytes | 345,600 | 921,600 | 921,600 |
| framebuffer KiB | 337.5 | 900 | 900 |
| words/line | 360 | 640 | 640 |
| words/frame | 172,800 | 460,800 | 460,800 |
| raw read MB/s (decimal) | 20.72 | 55.296 | 27.648 |
| 50 MHz clocks/total raster line | 1588.889 | 1111.111 | 2222.222 |
| aligned 256-bit native reads/frame | 11,040 | 28,800 | 28,800 |

A 16-bit, 50 MHz streaming word interface could carry at most
100 MB/s if it accepts a successful word every clock, with no gaps.
Scanout plus a full-screen blitter fill every refresh at 60 Hz
would require 110.592 MB/s before reads for copy/alpha, sound,
arbitration, CPU or DDR setup. Memory capacity is not the problem:
two 900 KiB buffers consume 1.76 MiB of the 128 MiB aperture.
For a writable framebuffer at word address A, A + 460799 must fit
in the 26-bit aperture; max aligned base is 0x3f8f800.
A separate stride-aware blitter, sprite x/y, raster counters,
line tags and valid MMIO geometry must be extended later.

## M3p1: actual DDR path with line-deadline workload

This simulation isolates bandwidth and admission rather than instantiating
an unfinished 720p renderer. It uses actual `atlas_hps_ddr_guard`,
`atlas_hps_ddr_backend`, five-master `atlas_mem_burst_arbiter` and
the existing `blitter` / `atlas_dma_word_bridge` and `sound_chip`.
Model video requests as successive aligned-Q32 scanline fetches. A
two-line store can prefill two rows during vertical blanking; previous
row released at the next line start. Exact deadlines use integer
rational 50 MHz clock count, rounded upward. Every streamed word
and terminal beat is checked against an independent address/data
oracle. Late work is retained rather than aborted, so cumulative
lateness measures sustained inability to keep up, not exact pixels or
rows that would be visible with the real stale-line skipping policy.
The line-start release is slightly more conservative than allowing
release immediately after the final active pixel. The test stops at
one complete raster period and reports any unfinished lines separately.

Load 0 = scanout only. Load 1 = actual four PCM voices plus an actual
720×480 blitter fill (172,800 word writes to independent back buffer),
load 2 additionally saturates a one-word CPU-style read master and
issues 128 simulated sprite tile bursts (2,048 words). The current
blitter geometry is intentionally not changed; count completed writes
as a genuine load, not a 720p blitter rendering claim. Native writes 'fill'
are independently checked for word address, byte enable and value;
they do not read back the backbuffer (video and audio never overlap
the written area). The native read fixture measures acceptance →
response with the same D + acceptance phase + 2 clocks and W blocked
phases as previous experiments. It is not a real DDR controller,
physical deadline guarantee, image, sprite compositor or HDMI test.

Reproduce: `python3 Tools/test_ddr_video_line_budget.py NEW_LOG_DIR --jobs 4`.
Select cases with repeatable `--case PROFILE:DELAY:WAIT:LOAD`; profile
48 is 480p, 60 and 30 are 720p refresh targets. `LINE_PASS` requires all
rows complete before their exact line-start deadline and full expected
word/command/native read counts. `LINE_DEADLINE` is an explicit
experiment result, never a passing timing test. Assertion, compile,
transport, data or PCM failure is a nonzero run and does not masquerade
as a deadline failure. Parser fixture tests reject inconsistent logs
and failed processes; injected read data and write byte-enable
faults are rejected by the actual scoreboard.

## Architecture strategy for 720p60

At 720p60 a 640-word scanline contains 40 native 256-bit lines
and 20 Q32 logical commands. The old backend serializes each
native DDR read before emitting its words. At long service latency
even idle scanout cannot fit the 1111-clock line budget. Alignment
removed redundant reads but not the serial wait. The next design
experiment is a bounded native multi-beat read or pipelined line
prefetch, not simply a faster pixel clock. Test exact native burst
capabilities of the generated HPS interface before use. Retain the
exclusive 128 MiB capability guard, one logical transaction owner,
no cancellation of accepted Avalon commands, response framing, and
drain/reset semantics. Independent multi-beat return buffer(s) should
permit native service to overlap logical data delivery, and must be
verified for backpressure, errors, revocation and address bounds.
A direct line-fetch datapath with banked line RAM may then remove
the 16-bit bottleneck from scanout itself, leaving the CPU and
blitter bus free for updates. Coalesced writes are a separate future
optimization; a single-word write remains valid for odd pixels and
other partial updates. Keep 480p fallback and require a new physical
74.25 MHz PLL, CDC/TimeQuest, HDMI and memory-load qualification.

## Observed line-budget matrix (W=2)

| Mode | D | Load | On time / complete / target | Min slack (clocks) | Blitter words completed | PCM samples | Result |
|---|---:|---:|---|---:|---:|---:|---|
| 60 | 0 | 0 | 720 / 720 / 720 | 125 | 0 | 0 | LINE_PASS |
| 60 | 0 | 2 | 2 / 564 / 720 | -173071 | 12761 | 3200 | LINE_DEADLINE |
| 60 | 2 | 0 | 2 / 715 / 720 | -6337 | 0 | 0 | LINE_DEADLINE |
| 60 | 2 | 1 | 2 / 618 / 720 | -113163 | 15325 | 3200 | LINE_DEADLINE |
| 60 | 4 | 0 | 2 / 673 / 720 | -52934 | 0 | 0 | LINE_DEADLINE |
| 60 | 4 | 1 | 2 / 610 / 720 | -122692 | 15139 | 3200 | LINE_DEADLINE |
| 60 | 4 | 2 | 2 / 464 / 720 | -284256 | 10503 | 3200 | LINE_DEADLINE |
| 60 | 14 | 0 | 2 / 520 / 720 | -222165 | 0 | 0 | LINE_DEADLINE |
| 30 | 4 | 2 | 720 / 720 / 720 | 492 | 33558 | 6400 | LINE_PASS |
| 30 | 14 | 2 | 2 / 686 / 720 | -76484 | 15426 | 6399 | LINE_DEADLINE |
| 48 | 4 | 2 | 480 / 480 / 480 | 567 | 21824 | 3204 | LINE_PASS |
| 48 | 14 | 2 | 480 / 480 / 480 | 203 | 10964 | 3203 | LINE_PASS |
| 30 | 8 | 2 | 720 / 720 / 720 | 252 | 22970 | 6399 | LINE_PASS |
| 30 | 10 | 2 | 720 / 720 / 720 | 190 | 21317 | 6399 | LINE_PASS |
| 30 | 11 | 2 | 720 / 720 / 720 | 23 | 17299 | 6399 | LINE_PASS |
| 30 | 12 | 2 | 395 / 720 / 720 | -57 | 16393 | 6399 | LINE_DEADLINE |
| 30 | 13 | 2 | 701 / 720 / 720 | -16 | 16860 | 6399 | LINE_DEADLINE |

Both 480p controls pass with full load. 720p60 passes only the
D0/no-competitor point among sampled profiles; D0/full load and
D2/no load already miss deadlines. At D4/no load 673 rows complete
within one raster period, only the two prefilled rows meet their
line-start deadlines because lateness accumulates. This does not
imply exactly 718 missing displayed rows after a real stale/drop
policy. The old serialized backend cannot sustain the target.

720p30 under full load passes D4, D8, D10 and D11. At D11
all 720 lines / 460,800 words / 28,800 native reads finish on time,
worst line slack is 23 system clocks (460 ns), all 6,399 PCM
sample checks match and 17,299 real blitter word writes complete.
D4 passes with 33,558 blitter word writes, 492 clocks worst slack.
D12 completes all rows but 325 miss deadlines; D13 completes all
with 19 misses; D14 remains overloaded. Correlated periodic
service is not monotone; no untested latency or physical HPS
guarantee follows. The monitor may not accept 720p30; the real
HDMI mode remains to be tested. No production RTL was changed.

## M3p2: overlap with an isolated native read FIFO

The experimental `Hardware/experimental/atlas_hps_ddr_backend_prefetch.sv`
retains one logical command and one outstanding native read. It can
start the next native read as the head line streams data. Two 256-bit
registers hold returned lines; the pending response reserves one slot.
One native line per command remains the actual interface protocol,
with no unverified multibeat assumption. The address counter includes
one additional sentinel bit at the end of the 128 MiB aperture.
The accepted logical address, length and certified base remain captured
until the terminal response; writes are unchanged single-word masked
operations. The isolated guard is an exact copy of the real guard
except its module name and backend instance type; a unit test checks
this invariant. There is no production source or board hierarchy
change. The candidate is selected only by the explicit line fixture
`--prefetch` switch.

122,858 isolated checks, 1,104 native reads, 17 native writes,
949 observed overlap cycles, 13,019 full-FIFO cycles, 21 simultaneous
pop/push edges; all 16 residues and lengths 1..32, top aperture
endings, malformed lengths/disabled reservation, immediate and
delayed returns, response stalls, exact address order, masked write
and neighboring lane checks. Guard test 46 checks and 4 native
operations including revoked held prefetch, two buffered lines,
drain and peer reset. Six deliberately broken implementations are
rejected. Yosys generic flatten/proc/opt/check no problems, no SCCs,
188 generic cells; no claim of fitted Quartus timing.

| Mode | D | Load | Source rows buffered | On time / complete / target | Min slack (clocks) | Blitter words | Result |
|---|---:|---:|---:|---|---:|---:|---|
| 60 | 4 | 0 | 2 | 720 / 720 / 720 | 131 | 0 | LINE_PASS |
| 60 | 4 | 1 | 2 | 389 / 720 / 720 | -27 | 17951 | LINE_DEADLINE |
| 60 | 4 | 2 | 2 | 2 / 559 / 720 | -178902 | 12452 | LINE_DEADLINE |
| 60 | 11 | 0 | 2 | 2 / 715 / 720 | -6340 | 0 | LINE_DEADLINE |
| 60 | 11 | 2 | 2 | 2 / 438 / 720 | -313446 | 9620 | LINE_DEADLINE |
| 60 | 14 | 2 | 2 | 2 / 393 / 720 | -364121 | 8579 | LINE_DEADLINE |
| 48 | 14 | 2 | 2 | 480 / 480 / 480 | 356 | 13180 | LINE_PASS |
| 30 | 14 | 2 | 2 | 720 / 720 / 720 | 177 | 19947 | LINE_PASS |
| 60 | 4 | 1 | 3 | 720 / 720 / 720 | 1084 | 17949 | LINE_PASS |
| 60 | 4 | 2 | 3 | 6 / 560 / 720 | -177854 | 12394 | LINE_DEADLINE |
| 60 | 11 | 0 | 3 | 127 / 716 / 720 | -5229 | 0 | LINE_DEADLINE |

The isolated overlap solves idle 720p60 D4, previously overloaded,
and with three logical rows buffered it passes D4 blit+PCM load.
D4 with the CPU-style saturated reads plus sprite load still fails
even with three rows. D11 idle is likewise not sustained. This
is a real simulated throughput improvement but not enough headroom
to choose native 720p60 as the dependable V1.0 graphics mode.
As agreed with the owner, the [854×480 fallback](atlas_video_854_profile.md)
is the preferred next implementation, initially scaled to standard
720p60 HDMI timing. Preserve native 720p60 as a later target.

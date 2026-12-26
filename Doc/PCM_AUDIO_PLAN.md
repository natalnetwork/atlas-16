# Atlas-16 PCM & HDMI audio implementation contract

Hardware reference: DE10-Nano user manual (2023-08-09), table 3-13
and §5.3 HDMI TX demo. ADV7513 has dedicated onboard FPGA I²S signals:
HDMI_I2S0 T13, MCLK U11, LRCLK T11, SCLK T12, all 3.3V.
This is the planned first stereo transport and avoids the conflict
between external XSD memory and legacy GPIO0 PWM. No purchase, no
GPIO0 changes. 48 kHz, 16-bit PCM in 32-bit I²S slots; need a verified
12.288 MHz audio PLL, MCLK forwarding/clock constraints, one owner of
ADV7513 I²C configuration and HDMI-audio capable sink. Separate audio
marker/tone diagnostic after video timing verification. Do not claim
physical audio until DAC/HDMI/sink actually tested.

Existing MMIO ABI in the teaching book: four PCM channels, bases
0x6310 + 6*channel; word address LO/HI, sample length in bytes,
sample period in 50-MHz core cycles, 8-bit unsigned PCM high byte
then low byte of each 16-bit SDRAM word, volume 0–255, CTRL bit0
play/start, bit1 loop. Rate 1..65535 (too fast may underrun); reject
zero length/rate and whole address range overflow rather than wrap.
Config latched when start accepted, live mix volume separate.
Stop immediately mutes but drains any already offered/accepted
request; restart while busy rejected. Four 4-word prefetch FIFOs,
one held/owned memory read per voice, shared round-robin single-word
commands and top arbiter. Prefill first word before first sample,
then exact rate period; if FIFO empty at scheduled tick, emit neutral
sample 0x80, report underrun, retain remaining samples; resume after
data arrives. Backend error stops voice. Nonloop completion after
last sample's full interval and loop boundary report block-refill
event (IRQ1), underflow/invalid config/DMA failure IRQ0. Distinct
source statuses per voice, do not treat internal FIFO fetch as an
interrupt flood. Future status-clear and actual controller routing.
First transport unit only I²S serializer, then voice, four-mixer and
common-bus integration, then deadline/sprite/audio stress and real
HDMI sound diagnostic. No copyrighted audio data in tests.

Implemented M4b1: `atlas_pcm_voice.sv` four-word FIFO, per-voice
descriptor, held/owned read, cancellation drain, high-byte-first
sample decode, precise period, block-boundary refill and fault
pulses. `sound_chip.sv` four independent voices via round-robin
single-word arbiter, two PSG squares, signed bounded 16-bit mono
mix duplicated to L/R (no panning claim), legacy PWM retained
only for non-XSD boards. Top adds audio as fourth memory master;
IRQ0 underflow/config/DMA fault, IRQ1 refill, IRQ7 MIDI receive/error.
MIDI read data clears RX_READY; reading status clears framing/
overrun; TX_READY zero (receive-only). Add PCM2/3 register symbols,
four RO PCM_STATUSx (active,busy,done,fault bits0..3),
PCM_ACK WO low4 per-voice status clear. All old symbols intact.
Actual HPS CPU-loaded sample data and audio ISR in top both
unavailable/error and XSD/success modes PASS. Four PCM channels at
period 1042 core clocks (~47.98 kHz) with full video and two other
saturated competing masters: four miss-free frames, 3,215 samples
per voice and 6,444 audio word replies, no underrun, worst refresh
267/350. No real DAC/audio or FPGA timing measurement.

Dedicated transport blocks `atlas_audio_mailbox`,
`atlas_i2s_tx`, `atlas_hdmi_audio_bridge` tested: coherent
CDC stereo pair, 32-BCLK slots/16-bit data/MSB one-bit delay,
startup silence and post-prime missing-pair fault synchronized
back to core. Need board wrapper PLL. [Cyclone V fractional PLL
supports fractional-N synthesis](https://docs.altera.com/r/docs/683694/current/cyclone-v-device-overview/clock-networks-and-pll-clock-sources)
and [PLL IP output frequencies are the closest realizable
settings](https://docs.altera.com/r/docs/683359/17.0/altera-phase-locked-loop-altera-pll-ip-core-user-guide/output-clocks).
Generate/request 50→12.288 MHz in Quartus IP, inspect actual
frequency/lock/jitter and timing; supply same board reset/PLL-lock
qualified reset to both audio mailbox domains. Not yet generated.
Verify ADV7513 I²C audio/HDMI mode via data sheet, one I²C owner,
physical audio pins plus actual audio-capable sink. Existing
graphics/RAM diagnostic project remains unchanged and separate.

## M4b2a — qualified board-facing I2S link

`atlas_hdmi_audio_link.sv` accepts an externally generated PLL MCLK
and lock. Loss of lock (even with the MCLK stopped) immediately asserts
both transport resets; deassertion is synchronized separately in each
clock domain. System readiness waits for actual audio-clock reset
release synchronized back to the system. Clock-loss fault is a single
system-domain event after a qualified link; board reset is not a fault.
MCLK is forwarded without fabric lock-gating; BCLK/LRCLK/SDATA are idle
on unqualified audio reset. The receiver must not consider an interrupted
frame valid. Coherent fresh samples are checked after restart. This
block is not itself an FPGA PLL or an ADV7513 register owner.

Next audio-specific diagnostic (separate from HF2): generate actual
Altera PLL IP for 50 MHz reference / 12.288 MHz out / locked output and
check generated frequency and fitter/time constraints; map HDMI_I2S0
T13, HDMI_MCLK U11, HDMI_LRCLK T11, HDMI_SCLK T12 with LVTTL per board
manual, never use GPIO0. Configure a single owner of HDMI I2C, not
both HPS and fabric. Review transmitter setup against ADI
[ADV7513 Programming Guide Rev B, sections 4.4.1–4.4.3 and table 55](https://www.analog.com/media/en/technical-documentation/user-guides/ADV7513_Programming_Guide.pdf).
Planned fields: 0x01–03 N=6144 for nominal 48kHz, 0x0A auto CTS + I2S
+ 256fs ratio, 0x0B rising sample edge/external MCLK enable and SPDIF off,
0x0C I2S0 only with standard I2S alignment and programmed rate,
0x14 word length code 2, 0x15 fs code 2 and preserve RGB input ID;
0x73 channel count two, 0x76 stereo speaker mapping; 0x44 audio
sample/NCTS packet enables (retain legitimate nonaudio packet flags),
0xAF HDMI mode. Verify packet defaults/reserved fields and exact register
values, programming order, actual sink EDID/audio ability; do not change
HF2's as-yet-unverified video script or claim a physical sound result.

## M4b2b1 — opt-in ADV7513 stereo profile and diagnostic core

The existing writer's `AUDIO_PROFILE=0` default still produces the
exact 31 original video script writes. The explicitly selected audio
profile first disables N/CTS and audio sample/InfoFrame packets, runs
the unchanged board video sequence, then sets auto CTS/I2S/256fs,
0x0B external MCLK rising-edge input and documented fixed field,
I2S0 standard alignment and stereo channel map, linear PCM channel
status and 16-bit sample length, speaker allocation stereo and frame
update; audio packet enables are last. Profile=1 output is 47 exact
wire-level I2C transactions against an independent ACK fixture, with
NACK and stuck-bus failure checks. Source: ADV7513 programming guide
Rev B section 4.4 and main register map, linked above. Audio test is
pure independent nonmusical 440/660Hz square-wave electrical test
signals, peak ±2048 (~−24dBFS); tone only after qualified link and the
single I2C config owner has finished. Switch disable produces silence;
lock loss or config failure latches a diagnostic mute until board reset.
`atlas_audio_diag_core.sv` does not instantiate the vendor PLL. Real
clock/pins/sink acceptance remains separate. `python3 Tools/test_audio_diag.py`
checks the digital core, including actual I2S output bit stream.

## M4b2b2 — separate AV board wrapper and generated IP gate

`atlas_av_diag_top.sv` combines HF3 phase-shifted video and diagnostic
stereo path under a single ADV7513 I2C owner; no CPU, GPIO0/XSD, HPS
or SD. Six existing manual-confirmed LEDs, three latched video switches
plus synchronized live SW3 tone mute. Four documented HDMI audio pins
and SW3 added to the 41 video pins (46 unique, unused pure tri-state).
`av_diag.qpf/.qsf/.sdc` reference real vendor-generated `atlas_audio_pll.qip`
(not present yet); separate host fixture only in test. Board wrapper
checks 3,377,219, all 131072 pixels with stress, 47 I2C writes, 51,865
I2S bits and live mute. See `Hardware/audio_selftest/README.md` for exact
Quartus PLL generation request and physical review gates. Preliminary
SDC derives actual PLL clocks; I2S SCLK/data timing cannot be finalized
until fitted clock hierarchy/phase exists. Audio tSU/tH each 2ns from
[ADV7513 Rev.B data sheet Table 1](https://www.analog.com/media/en/technical-documentation/data-sheets/ADV7513.pdf),
with provisional board skew budget still to be validated. No bitstream
or physical I2S validation asserted.

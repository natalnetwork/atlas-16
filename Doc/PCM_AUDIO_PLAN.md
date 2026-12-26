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

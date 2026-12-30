# CODE2a — bounded optional serial CRC interface (isolated candidate)

Sebastian approved the CODE1 recommendation: CRC hardware first, then
integer math, leaving the classic Hack CPU unchanged. This first
qualification is a small local arithmetic device and actual native
driver in an isolated CPU fixture. No production address allocation,
top/QSF/IRQ, board or ROM release; no file/owner authority is granted
by the device. Existing CODE1 no-stall fixture optimized for comparing
datapaths, not a safe production bus protocol. This candidate uses
bounded status polling instead of an indefinitely held CPU.

## Candidate aperture and state protocol

Only in this explicitly selected test configuration, propose
0x6600–0x6607 (CPU word addresses), which is within the current
reserved 0x6487–0x6FFF region, outside the proposed NE2000
0x6500–0x651F and prior optional selector/display fixtures. Canonical
memory map stays reserved until separate top integration and collision
review. Never use the earlier CODE1 0x7F00 fixture address on the real
bus: it is inside the external bank window.

| Offset | Access | Contract |
|---|---|---|
| 0 | RO | Capability 0xC319 when enabled/selected |
| 1 | WO | 0 ABORT, 1 START when idle; others fault |
| 2 | RO | Bits 0 READY, 1 BUSY, 2 DONE, 3 FAULT; accepted count bits 12:8; all other bits zero |
| 3 | WO | One 16-bit MSB-first word while READY only |
| 4 | RO | CRC bits 31:16, only when DONE |
| 5 | RO | CRC bits 15:0, only when DONE |
| 6–7 | RO 0 | Reserved in fixture |

Enable low, reset, unselected read and every non-readable offset return
zero. Only selected retired writes can have an effect; driver never
uses read-modify-write on device registers. ABORT clears all session
state and pending arithmetic unconditionally. START resets to seed
FFFFFFFF, count0 READY. Each accepted word increments count and starts
16 serial clock edges. No new input can be accepted while BUSY.
After word19 completes enter DONE with immutable result until ABORT;
the 20th word, write to read-only/reserved, repeated START, illegal
command or DATA while busy/not active are sticky FAULT, discard result,
require ABORT. Invalid reads have no side effects; no partial/result
data is returned. CRC polynomial 04C11DB7, normal MSB-first, no final
XOR, same 19-word format. Endpoint has no bus-master capability,
memory/authority writes, DMA or IRQ; if disabled while busy, reset at
next clock edge and read data suppressed immediately.

## Native optional driver

Tools/atlas_crc32_optional.py returns a source-only alternative
to the exact SNAP_CRC routine. Compare capability with 0xC319 by
16-bit addition; on absent capability use the exact previous native
routine (renamed entry only), no other device access. On capable path
ABORT/verify idle, START/verify READY1, feed input word, check full
expected accepted count and BUSY versus READY/DONE; never advance
based on a bare ready bit. Compare both expected alternatives against
one captured status sample; it may change between loads. Bound each
word to 32 status polling attempts; unexpected status/timeout
best-effort ABORT and recalculate from the original immutable buffer.
Read both result words, recheck full DONE/count, ABORT and verify zero.
Only then return. Fallback recomputes from original buffer, not
partial hardware result. Reuse existing scratch 280..286 (relocation
would be performed by existing DOS linker), input 450..468 remains
unchanged, outputs 281/282, original indirect return in 299. CPU
ALU/ISA, owner/lease and bank-switch protocol untouched.

This is a numerical accelerator, **not an authority or integrity
boundary**. It must not be used by unrelated code while a ROM CRC
routine holds the existing exclusive DOS gate. Actual IRQ handlers
must not access these registers or scratch; test and inventory that
before linking. Classic decode and optional disabled profile must
remain inert; top-level integration is still required. A device
returning a plausible but false result cannot substitute for
independently verified immutable bytes/owner/lease; the normal
CRC comparisons and all subsequent verification remain mandatory.
No MMIO request to HPS and no arbitrary address, pointer or DMA.

## Test results

- Real isolated serial endpoint: 13,470 checks, 36 complete
  19-word transactions. Validate each word takes exactly 16
  processing clocks, boundary count and result, repeated result
  reads, partial reads zero, abort/reset/mode loss midword, excess
  data, writes while busy/read-only, repeated START and unknown
  commands, unselected writes ignored. Inert endpoint RED fails
  capability; five compiling semantic mutants rejected.
- Actual synchronous Hack CPU optional routine: 32 inputs × six
  cases = 192 exact oracle checks. Hardware absent, good, stuck
  BUSY, unexpected accepted count, START fault, and failure of
  DONE/status after both result words read. Bounded timeout,
  proper control and word order, immutable input, scratch access
  guards, exact result and fallback entry, no RMW, all checked.
  Inert software-only driver RED failed capability check.

| Profile | Median logical clocks |
|---|---:|
| Original native CRC (CODE1, same 32 inputs) | 25,888 |
| Capability absent, old software path | 25,900 |
| Real isolated serial endpoint with checked driver | 1,614 |
| Stuck BUSY then software fallback | 27,154 |
| Wrong count then fallback | 26,026 |
| START fault then fallback | 25,934 |
| Final status fault then fallback | 27,492 |

The robust optional path is ~16.0× faster in this exact
no-wait logical setting; less than the earlier special direct
stall fixture's 57×, because we now include bounded validation and
polling. At hypothetical 50 MHz, 1,614 clocks = 32.28 µs,
not a measured DE10-Nano time. Absent hardware adds six
retirements; fault paths bounded, same numerical output.
No full owner/GUI speedup claim. Exact
[cycle ledger](atlas_crc32_optional_driver_v1.json).

Next: opt-in real top decoder and classic isolation including
actual CPU memory intents, reset and IRQ, selected reserved aperture
confirmation and linker relocation in isolated eight-bank real
owner/lookup candidate. Preserve all prior software/fault/revocation
tests, compare full linked owner path and physical fit. Need
capability absent/failed fallback, no address alias and no untrusted
MMIO path. Only then decide production register map and SDK profile.

```sh
PYTHONPATH=Software/tools python Tools/test_atlas_crc32_mmio.py --iverilog-root "$IV"
PYTHONPATH=Software/tools python Tools/test_atlas_crc32_driver.py --iverilog-root "$IV" --report "$D/crc-driver.json"
```

Actual Yosys 0.52 Cyclone-V mapping of the *whole isolated
endpoint* (core + command/count/status, not top address decode):
114 ALUT cells including arithmetic, 60 FF, one NOT, no DSP/M10K.
Zero-delay mapped netlist replayed the same 13,470 checks/36 sessions.
No actual packed ALMs or timing/route claim.
[Mapped evidence](atlas_crc32_optional_mmio_mapped_v1.json).
Run `PYTHONPATH=Software/tools python Tools/profile_atlas_crc32_mmio_resources.py --iverilog-root "$IV" --yosys-root "$YOSYS" --report "$D/crc-mmio-map.json"`.

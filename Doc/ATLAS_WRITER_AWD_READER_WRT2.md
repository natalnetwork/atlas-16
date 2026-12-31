# WRT2 — Read the native Writer format without allocating a document tree

The WRT1 Python format/ODF reference is now paired with an independently
written portable C AWD1 reader. It is an intermediate system-library
component for eventual HPS and native rendering, not the native
Writer GUI or a new guest syscall.

- The reader checks every field, canonical record, UTF-8 byte sequence,
  font/size/style flag, margin, tab, inline object, length and exact EOF.
  Latin/accent/symbol character coverage is frozen in the format,
  including descriptions. No dynamic allocation within the C module.
- The entire buffer is validated before any visitor is invoked. Typed
  events contain relative byte offsets and counts, not serialized
  machine pointers; the caller owns the immutable input. A malformed
  document returns an error offset with zeroed info and no visitor.
- PNG compressed container CRC/order and dimensions, JPEG marker and
  entropy-scan structure and dimensions are bounded. Neither is a
  decoded raster or complete compressed-pixel/EXIF validation. Full
  image decode and actual display remain a separate HPS/graphics task.
- A second metadata-only image pass is safe only while the same
  caller-owned buffer is immutable after complete validation. It
  avoids duplicate checksum scanning when building the actual
  paragraph/run/object sequence.
- WRT1's example ODT and AWD bytes are unchanged. Python and C share
  the frozen supported script range, and the ODF regression remains
  exact except documented LibreOffice twip rounding.

## Measured evidence

| Check | Result |
|---|---:|
| Independent Python/C model and typed event comparisons | 123 |
| Explicit malformed structural cases | 20 |
| Every truncated prefix of mixed model | 1,178 |
| Compiling defective C variants rejected | 10 |
| Actual x86 versus QEMU ARM Cortex-A9 result match | 7 |
| CRC input bytes, 923,404-byte PNG, full second pass | 1,846,520 |
| CRC input bytes, metadata-only second pass | 923,277 |

Observed alternating x86 median times on the reference host: 6.29 ms
versus 3.16 ms, same typed events and summary. The deterministic CRC
byte reduction is the meaningful evidence; native Hack+ CPU cycles
and physical HPS performance have not been measured. ARM fixture
compiled with GCC 14.2 for Cortex-A9 hard-float, statically linked,
executed in QEMU 10.0.13; four valid documents (including WRT1
published 12,161-byte example) and three invalid yield identical
observations; no visitor on invalid. See `Spec/atlas_awd_reader_tests_v1.json`,
`Spec/atlas_awd_reader_arm_v1.json`, `Spec/atlas_awd_reader_cost_v1.json`.

The C object contains no physical MMIO, mount, journal, storage
write or hardware permission. Actual layout, native program loading
and Writer editing/display/save must still be integrated and tested.

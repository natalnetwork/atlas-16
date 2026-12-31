# WRT2 — bounded portable AWD1 structural reader

The WRT1 external ODF codec produces AWD1. Before the native Writer
may render an imported document, a small reader must validate the
record without ZIP/XML or large dynamic allocations on the guest.
This portable C reference runs on host and cross-builds for ARMv7;
it is not yet a Hack+ ROM driver or native Writer renderer.

Public API validates immutable byte ranges (max 4 MiB), then visits
paragraph and inline items in order. Little-endian numbers read byte
by byte; no alignment assumptions or casts to on-disk structs.
The entire document is scanned before the first visitor callback.
Offsets refer only to the same caller-owned immutable buffer; a
picture event explicitly means *structurally bounded encoded image*,
not decoded/safe pixels. Full PNG/JPEG decompression remains the
independently bounded HPS raster decoder's responsibility.

Validate all WRT1 limits: page margins, paragraph count/alignment,
monotone in-page left tabs, item/total text/image count and lengths,
font and style flags, canonical adjacent-run merging, strict UTF-8
and frozen allowed Latin/accent/symbol ranges for text/description,
exact EOF, PNG/JPEG actual header dimensions (<=2048), canonical
PNG chunk order/CRC and IEND, JPEG bounded marker/scan structure and
EOI. Reject EXIF rotation at full reference codec; the C reader does
not interpret EXIF/ICC and never emits a raster. Both layers must
pass before decoding pixels. No MMIO, mount, journal or file write.

Test: independent Python model generates AWD1; compare all output
events and offsets against model and test oracle, 120 seeded documents,
invalid/truncated bytes, image metadata and compressed container checks,
no callback on invalid, explicit callback abort. Strict C warnings;
cross-compile actual Cortex-A9, execute ARM in QEMU when available.

## Results and exact validation boundary

The host C reader has no heap allocation. It scans the immutable
buffer in full and then visits one paragraph or typed inline object
at a time using offsets into the original buffer. It exposes no
decoded image. PNG validates chunk CRCs/order, IHDR dimensions and
IEND; JPEG validates bounded marker/entropy-scan structure, SOF
dimensions and exact EOI. Progressive JPEG and indexed PNG fixtures
were accepted. This is deliberately not full compressed-pixel
validation and JPEG EXIF/ICC semantics belong to the separate
decoder. Alternative-script metadata/description outside the frozen
Latin/accent/symbol subset is rejected by both Python and C.

123 exact event/model comparisons (120 seeded + mixed/progressive/
indexed model), 20 explicit defects, 1,178 exact truncated prefixes,
10 individually compiling defects rejected, visitor abort and
no partial visitor verified. Original published example bytes remain
unchanged. The existing Python ODF suite reran with 35 negative cases
including the description subset.

Actual GCC14.2 cross-build for ARMv7 Cortex-A9 hard-float, linked static
fixture executed on QEMU 10.0.13 with exact output match against x86:
four valid models, three invalid, including the 12,161-byte published
example with 34 events, 18 paragraphs, 16 inline items and 2 images.
This does not prove execution on the DE10-Nano HPS kernel.

Optimization: the second, visitor pass needs only image metadata from
the already validated immutable payload, not a second full PNG CRC or
JPEG scan. For the 923,404-byte PNG fixture, exact checked CRC byte
count falls from 1,846,520 to 923,277. Alternating host x86 runs gave
observed medians about 6.29ms and 3.16ms; outputs are identical. These
are observed host measurements, not guest instructions, FPGA timing,
or a physical HPS guarantee. Caller must preserve buffer immutability
and not alias output structures with source; no file/ROM changes.

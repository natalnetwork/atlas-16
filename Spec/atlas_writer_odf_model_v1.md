# AtlasWriter AWD1 + ODF 1.2 subset (host reference)

The filesystem and physical board remain first acceptance dependencies.
In parallel, define a bounded typed model for the planned portable Writer
format. This is a PC/HPS-side reference, not a released native Writer,
full ODF editor, guest API, or physical HPS execution claim.

Model: A4 portrait (21,000 × 29,700 units of 0.01 mm); integer page
margins, paragraph alignment (left/center/right/justify) and ordered
left tab positions relative to text margin. Text runs support FreeSans,
FreeMono and FreeSerif, point sizes in half-points, bold/italic/underline,
printable Unicode Latin-script subset, combining accents and common punctuation/symbols (including space, tab, LF; no control or surrogate)
and embedded inline JPEG/PNG with explicit width/height and optional
description. BMP input is decoded to PNG. Mixed run styles are retained;
adjacent same-style runs canonicalize. Image bytes are bounded and
validated by decoding (max 2048 × 2048 pixels and 2 MiB per image).
The existing native ASCII Writer renderer is not extended by this codec.

AWD1 little-endian: 4-byte magic, version u16, four margin u16 values,
paragraph count u16; each paragraph: alignment byte, tab count byte,
item count u16, tabs u16; text item: type 1, font ID byte,
half-point size u8 (12..144), flags byte, length u16, UTF-8 bytes;
image item: type 2, MIME ID byte, width/height u16, description length
u16, data length u32, description UTF-8 and image bytes. All structures
must have exact length, canonical model, no trailing bytes. 256 paragraphs,
2048 inline items, 16 images, max 65,535 UTF-8 text bytes, complete
document <=4 MiB, tabs <=16 per paragraph. Page defaults 2cm margins.

ODF uses standard OASIS OpenDocument 1.2 (schema and package): uncompressed
first mimetype; content.xml + styles.xml + manifest; text:p/text:span,
text:s, text:tab, text:line-break, fo:text-align, style:tab-stops,
style:text-properties, as-character draw:frame/draw:image, A4 master
page layout. Embedded image paths only; names generated from content
SHA-256. No scripts, links, macros, dynamic fields, drawings, tables,
headers/footers, lists or page breaks in v1. Only a documented
supportable subset, not a promise to interpret every ODT. Unsupported
structure/style is an explicit exception; original file is untouched.
No silent fallback to lossy conversion. Explicit create-only export.
Office metadata/settings are not part of the native model; only the
supported document subset is eligible for a separately named copy.
Import uses bounded archive parsing without extraction, duplicate/path/
size/encryption/compression/manifest checks, DTD/entity/network rejection,
bounded XML trees and strict visible used style properties. Do not trust
an ODT's claimed image media type without actual image decoding.

Acceptance: independent binary oracle, malformed/truncated models,
exact own ODT roundtrip, OASIS schema validation when available,
actual headless LibreOffice open and re-save with exact text, font/style and embedded picture bytes; bounded 0.02 mm margin/tab/image dimension quantization, independently inspect rendered PDF page and text.
Unknown/unsupported features reject instead of silently vanishing;
malicious/oversized packages never produce a document or overwrite.
Reference CLI creates a new file only. Native editor and HPS drive
integration follow qualified storage, not faked by desktop conversion.

Primary references: https://docs.oasis-open.org/office/v1.2/os/OpenDocument-v1.2-os-part1.html
and https://docs.oasis-open.org/office/v1.2/os/OpenDocument-v1.2-os-part3.html .

## Verified reference

120 seeded models + the concrete image-bearing document roundtrip
exactly in AWD1 and own ODF 1.2. 34 malformed/unsupported examples
rejected; 11 individually executing faulty variants rejected. Actual
ODF 1.2 content/styles/manifest conform to the independent official
RelaxNG schema. The headless LibreOfficeDev 26.8 test re-saved as ODF
1.4; only the recognized representable subset is imported. It retained
all text, font styles and both exact raster byte streams. Layout-unit
normalization differed by at most 0.01 mm; its actual PDF has one A4 page,
two images and the expected FreeSansBold, FreeMonoOblique and FreeSerif
fonts. This is an office renderer test, not native Writer rendering.
Metadata/settings omitted intentionally in a newly named copy. No
overwrite of original file. Unsupported script/font effects/objects
are rejected rather than rounded or silently omitted.

Actual existing C durable FWR transaction writes 1,178-byte WORD.AWD
and 3,512-byte WORD.ODT in two generations after guarded PC file
capture; the immutable prior is retained and actual C interchange
exports both files. Real FAT32-format regular images were independently
checked with dosfstools fsck and mtools readback. This is not a guest
write syscall or mounted USB/HPS operation.

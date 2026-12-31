# Planned Atlas16 application and exchange scope

Project priority: a safe filesystem is the first acceptance dependency;
then dynamic shared Window/VDI/AES, Writer and the rest of the Office
suite. All proposed features below are open unless covered by a
specific verified milestone. No compatibility or hardware claim.

## Storage and interoperable files

DE10-Nano User Manual, section 3.7.6, describes the HPS USB 2.0 OTG PHY
and Micro-AB connector. A USB mass-storage stick in host mode can be
handled through HPS Linux. Qualify USB/FAT32 using a synthetic image
first; actual device identity, removable-media mount/revoke, hot
unplug, short I/O, read-only media, bounded retries, file replacement,
flush, reopen, exact result, failed write and controlled unmount/eject.
Never change an attached real device without a separate approved test.
The POSIX AtlasFS generation store and FAT32 are distinct durability
contracts; do not assume FAT supports hardlinks or the same directory
sync semantics. AtlasFS v1 names stay bounded (16 ASCII characters);
future long FAT32 names need explicit handle/name mapping, never
silently truncate or alias.

## AtlasWriter — early WYSIWYG word processor

Separate from the code editor. Existing Writer has one shared text
buffer and native font choices/profile, not full paragraph layout.
Target: page and margin view, ruler with actual tab stops, paragraph
left/center/right/justified alignment, multiple fonts and sizes,
bold/italic/underline, inline image objects (JPEG/BMP input, PNG when
needed for exchange), Open/Save/Print Preview. Real print device
drivers require separate qualification. Retain plain TXT/WOPEN.

Use ODT (OpenDocument Text) for interoperability with LibreOffice
and OpenOffice on Linux/Windows, initially a documented ODF 1.2
subset. Compact typed native document model, HPS-side bounded ZIP/XML
and image decode, native renderer/Blitter for actual page display.
Validate package entries, duplicate names, path traversal, decompression
limits/CRC, XML DTD/entity/external network prohibition, image dimensions
and type. Embedded data only, no scripts/macros/external references
executed. Unrecognized styling or objects require explicit unsupported
status/read-only choice, never silently save a lossy conversion on
top of the original. Roundtrip own ODT plus actual office application
re-save (where available), independent document-model equality and
real guest page/render/open/save/restore acceptance.

References: [OASIS ODF 1.2 schema](https://docs.oasis-open.org/office/v1.2/cos01/OpenDocument-v1.2-cos01-part1.html)
and [OASIS ODF 1.2 package specification](https://docs.oasis-open.org/office/v1.2/cs01/OpenDocument-v1.2-cs01-part3.html).
Interoperable subset first, not complete ODF or Microsoft binary format.

## Subsequent applications

- Native spreadsheet (OpenOffice Calc as functional reference; distinct
  from the existing tiny Calc arithmetic demo). Cells, formulas, errors
  and ODS interchange; bounded recalculation and storage tests.
- Small relational database: tables/field types, primary/foreign keys,
  insert/update/delete, selection/filter/join, CSV exchange and durable
  commit; no claim of ODB compatibility.
- Original Breakout-style blockbreaker, then a humorous native graphical
  adventure in the tradition of early AGI titles; original characters,
  locations, riddles and audiovisual assets. Use them as API/language tests.

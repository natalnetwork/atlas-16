# WRT1 — ODF interchange and compact native document reference

The user-requested Writer office subset is now embodied in a bounded
document format and host-side reference codec. The existing native
Writer app remains a plain-text app, and the FPGA/HPS/USB acceptance
is still pending. No new ROM instructions, guest syscalls, browser
editor or hardware access were added in this milestone.

- AWD1 is a compact little-endian typed document record with A4
  portrait margins, paragraph alignment and up to 16 left tab stops,
  styled Latin-script UTF-8 runs (including combining accents), three
  FreeFont families, half-point sizes, bold/italic/underline, inline
  JPEG and PNG. BMP input is decoded to PNG. All limits and exact
  field layout are in `Spec/atlas_writer_odf_model_v1.md`.
- `Tools/atlas_writer_odf.py` imports the supported OpenDocument Text
  subset and exports standard ODF 1.2. Reject unfamiliar visible
  structures/styles, package ambiguity, external image URLs,
  DTDs/entities, scripts, malformed or oversized images, unsupported
  characters, and ambiguous plain XML whitespace. The import does
  not extract an archive, use a network resource, execute macros,
  perform device operations or overwrite the original. Office
  metadata/settings are not part of the compact native model; the
  user must create a separately named document copy.
- Explicit create-only PC command:
  `python Tools/atlas_writer_odf.py import-odt ORIGINAL.ODT NEW.AWD`
  or `... export-odt NEW.AWD COPY.ODT`. Requires Python and Pillow
  for bounded raster decode.
- `Tools/build_atlas_writer_odf_example.py` generates an original
  demonstration with mixed fonts, paragraph alignment, three-column
  tab layout, an inline JPEG diagram and BMP-derived PNG. See
  `Doc/Examples/AtlasWriter-Beispiel.odt`. Its accompanying PDF is
  actually rendered in LibreOffice, not a mock screenshot or the
  native Atlas16 framebuffer.

## Verification

- 120 seeded document models and the concrete mixed image-bearing
  model roundtrip byte-exact in AWD1 and semantically exact in own ODT;
  34 malformed/unsupported inputs and 11 separately executing
  deliberately faulty Python variants rejected. Read-only source and
  create-only CLI verified. Explicit expansion bounds protect against
  repeated whitespace markup, duplicate entries and compressed sizes.
- Three actual RelaxNG validations passed (content.xml, styles.xml,
  META-INF/manifest.xml) against the official OASIS OpenDocument 1.2
  schema and manifest schema. [ODF 1.2 schema](https://docs.oasis-open.org/office/v1.2/os/OpenDocument-v1.2-os-schema.rng), [manifest schema](https://docs.oasis-open.org/office/v1.2/os/OpenDocument-v1.2-os-manifest-schema.rng).
  SHA-256 schema ca5d2510858c6f922b20cd27dc76d34959c1a976b9dfc6b5caeadbebfc83dbbb;
  manifest 75f972902bc785c15e51fb4e112e2f1b24e2327829eb54786cf8687ee39c7631.
- Actual headless LibreOfficeDev 26.8.0.0 alpha re-saved the document as
  ODF 1.4. The supported text runs/styles and both raster byte streams
  are identical, all layout dimensions differ by at most 0.01 mm from
  office twip quantization. PDF: one A4 page, two images, expected
  German text, genuine FreeSansBold, FreeMonoOblique, FreeSerif fonts.
  The first output accidentally forced a page break per paragraph
  via the common paragraph master-page attribute; the actual PDF
  test caught this, corrected export and reject explicit master
  page change on import. Windows and OpenOffice are not tested.
- Actual C guarded interchange stages externally re-saved ODT bytes,
  verifies SHA-256 and converts only supported content. The existing
  durable FWR C transaction is driven with trusted fixture ingress
  (not a real guest). Two commits write WORD.AWD (1,178 bytes) and
  WORD.ODT (3,512 bytes), generations 1/2, retained prior verified;
  real C export of both files is byte exact. Corrupt ODT, stale receipt
  and existing destination refused without damage. The regular image
  FAT32 format is independently validated by mtools and dosfstools;
  a PC-origin ODT is imported and Atlas ODT exported/read back
  byte-exact. No mounted FAT32/USB, physical HPS or native Writer save.
- Reports: `Spec/atlas_writer_odf_tests_v1.json` and
  `Spec/atlas_writer_odf_exchange_tests_v1.json`.
- Next native work: C/guest AWD1 parser, native paragraph/inline layout,
  Writer save/open UI and actual HPS codec route, with the qualified
  native file service (filesystem still acceptance priority).

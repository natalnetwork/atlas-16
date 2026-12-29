# M9a/b candidate: AtlasWriter 0.1 shared native text engine

The first Writer reuses the actual AtlasEdit bytecode generator's
bounded document and cursor/event editing logic. The program is a
distinct ATX3 BOTH application, not a browser text area. GUI shows a
white document-width viewport on its standard ROM background; TEXT
shows the same 56-column content. F1 preserves the document and
cursor; Writer deliberately has plain text, no syntax coloring or
automatic code indentation. Navigation/editing are shared with
AtlasEdit; 1024-character ASCII and LF limit is unchanged.

Launch empty with RUN WRITER.ATX or RUNGUI WRITER.ATX. A candidate
explicit WOPEN NAME.TXT opens a verified existing source as the same
one-shot native editor seed mechanism, selecting Writer's plain
profile; ordinary OPEN/NEW still launch AtlasEdit, so no existing
programming workflow changes. No automatic writing. An exact-code
and paired-state/frame verifier permits PC text/immutable image-copy
export for Writer separately from AtlasEdit. Filename identity alone
does not authenticate executable code.

The first print-layout contract uses the same fixed 56 columns in
TEXT and GUI. GUI viewport width 792 = 8 + 56*14 logical pixels.
Writer native renderer uses 14-pixel cell advance (other apps retain 16) and max(17,
AFN1 lineheight) row pitch; whitespace/newline and hard-wrap match
exactly in a deterministic offline A4 print reference. This is
a document-width viewport, not a full on-screen paginated WYSIWYG
page with rich text. Print pages will be generated from the same
source, AFN1 glyph bitmap and fixed cell grid, without using a host
substitute font. Page breaks, richer fonts/styles, document size
beyond 1024 characters, native Writer format, spool/USB/IPP transport
and physical printers remain separate steps.

SDK0.11 integrates WOPEN with the existing selector offset RAM9665=6
and seed identity 2 (RAM9905); identity 1 remains AtlasEdit. Scratch
RAM3095 holds the native cell advance. The combined ROM is 32728
words (40 words free). The PDF is a PC-side explicit download, not
a native printer driver. The source verifier checks code, paired
bank identity, cursor/length and the published frame; the font
validator checks the active AFN1 bank and dimensions. A4 coordinates
are deterministic; glyph bits become vector rectangles rather than
host substitute fonts, and output is not searchable PDF text.

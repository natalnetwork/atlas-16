# Atlas OS native console / CLI plan (M6c)

The guest will render and accept commands on the Atlas CPU, not on the
Linux helper. Existing Classic/Hack+ bootstrap and optional profiles stay
unchanged. This is a staged plan, not completed functionality.

## M6c1 — text console

- First console profile can use an original fixed-width 5x7 pixel font
  in an 8-row cell, one 16-bit screen word per character cell (32
  columns), with a 28-row terminal area below the startup banner at
  y=32. The original LSB-left bit order is preserved. Later packed
  8-pixel cells and scrolling can be optimized in the graphics library.
- Reserve a documented font RAM range in the console-only profile,
  e.g. 6144..6911 for 96 ASCII glyphs ×8 rows (space through 0x7F),
  leaving application memory from 6912. Generated original glyph
  constants should be static, deterministic and inspectable; do not
  import an unlicensed font. Lowercase should display as itself, not
  silently modify file contents. A replacement glyph is explicit for
  unsupported control/extended characters.
- Store cursor, rendering scratch and bounded input buffer only in
  documented unused kernel workspace. The Classic base is SCREEN,
  Hack+ uses the same logical monochrome framebuffer through bank
  windows 0/1; select bank based on word offset and restore bank 0
  after the operation. Do not write outside screen or change video mode.
- Define newline, carriage return/backspace, line wrap and a clear-
  on-bottom initial policy (later true scrolling). Render first a
  fixed prompt in both modes. Actual RTL fixtures compare exact pixel
  words in both stores, including edge and bank-boundary cells, and
  ensure no adjacent corruption. Check keyboard progress and timer
  across rendering.

## M6c2 — cooperative command input and help

- Use existing guest RAM24/25 key-event service and bounded line buffer.
  The current HPS keyboard register is a current-key sample, not a
  FIFO. Document no key auto-repeat and possible dropped samples at
  very high event rates until a FIFO is implemented. No unbounded input
  or interpreting untrusted byte strings as executable code.
- Handle printable ASCII, enter, backspace, overflow rejection, prompt
  and a small built-in HELP response. Keep console/file/sector services
  serialized; add progress/command state rather than blocking waiting
  for storage. Actual HPS keyboard mailbox fixtures type multiple
  commands with release/repress, check text words, invalid command and
  overflow, Classic fallback. No need for a physical DE10-Nano until
  logical test gates pass.

## M6c3 — AtlasFS commands

- MOUNT performs command 1 then 2 through the validated filesystem
  service and exposes header/directory errors distinctly. Classic
  reports no extended storage.
- TYPE / CAT accepts one canonical name, uses command3 and then command4,
  waits for complete verified length/result before displaying at most
  the bounded 4 KiB staging file. Control bytes rendered as explicit
  escapes or prescribed line control; never execute arbitrary bytes.
  Empty, missing, too-large, corrupt, unavailable, and interrupted
  cases have clear output; no partial-content publication.
- DIR uses a separately bounded listing/validated metadata reader; do
  not reuse unverified raw sector bytes after a valid mount. Provide
  pagination if needed (256 entries), and stable formatting.
- Program loading, larger-file streaming, writable filesystems, full
  desktop/GUI and printing are subsequent gates. No physical SD/HPS
  memory access is authorized by console simulation.

# Atlas OS functional runtime — next independent test target

The existing self-contained Classic browser emulator is an instructional
Hack CPU model, not an FPGA/timing simulator. While physical DE10-Nano
DDR initialization and reservation await real test evidence, a separate
Hack+ functional runtime would give the native Atlas OS ROM a practical
desktop test path. Do not replace or silently change the original Classic
runtime, and do not claim this is physical DDR/HDMI verification.

## Initial scope

- Reuse the existing independently tested Hack A/C instruction semantics
  (15-bit A-address/PC, simultaneous dest rules, exact jump conditions).
  Load the real assembled Atlas OS ROM from the selected profile —
  do not rewrite the shell, filesystem or renderer in JavaScript.
- Implement the logical RAM/Classic screen/KBD address map and Hack+
  bank register/window with bounded sparse external word storage.
  Preserve 1bpp LSB-left framebuffer semantics and boot's default base.
  Keep extension writes inert in Classic. Other unmodeled devices must
  be diagnosed or explicitly inert, not fabricated as working.
- Model the timer and precise guest IRQ context (source2, enable, mask,
  pending, vector, explicit ACK and IRQ_RETURN, saved A/D/next PC);
  use a stated instruction-step clock model, not real FPGA timing.
- Model only the read-only indexed sector guest mailbox. An immutable
  regular AtlasFS image selected explicitly in the browser provides
  bounds-checked 512-byte sectors; requests complete on a later
  scheduler step, indexed read validity/terminal error/ACK enforce
  ownership. No browser host disk writes, OS execution or network access.
- Implement a physical-key-to-Hack sample mapping, including Enter128/
  Backspace129 and ASCII. Support user-paced input and clear status
  that the firmware has no FIFO. Display the actual framebuffer array
  produced by the ROM (nearest-neighbor pixels). Expose mode, boot
  status, instruction counter and bounded step/run/pause, not
  fabricated MHz performance.
- Keep output self-contained/offline, no external scripts/fonts or
  data collection, local fixture image only when user selects it.
  Simulated CPU code and untrusted image contents are data, not host
  instructions.

## Acceptance

1. Node or equivalent functional unit tests compare Classic core
   vectors against the independent Hack oracle and verify bank isolation,
   timer IRQ save/return, sector request/read-valid/error/ACK.
2. Execute the exact assembled shell ROM in Classic and Hack+ through
   bootstrap (not mocked RAM results); verify status markers and prompt
   pixels. Drive real guest keyboard sample codes.
3. Build a deterministic safe demo AtlasFS regular image from original
   short text files; exercise guest MOUNT, TYPE, DIR and MORE, verify
   exact output words and invalid/missing/file checksum cases. Do not
   bypass guest validation by precomputing command results in the host.
4. Integration smoke test in browser, verify run/pause, keyboard,
   file picker and rendering; independently keep the earlier actual
   RTL checks valid. Ship as an optional functional test build with
   explicit physical limitations.

## Native programs and writable storage (after runtime/CLI)

The current CPU fetches a separately loaded ROM; a guest command
must not pretend data RAM is executable. A safe first native program
manager can validate a bounded, versioned interpreted bytecode image
(e.g. stack operations, arithmetic and explicit OS calls) and execute
it on the Hack+ guest, with resource/stack/branch bounds. No new
hardware opcodes or dynamic executable memory should be assumed.
Separate native Hack assembly ROM loading remains host-controlled.
The subsequent BASIC language can target this interpreter or its
documented VM, with verified semantics and error handling. Establish
an explicit ABI rather than exposing kernel scratch.

Writable AtlasFS needs an independently designed crash-consistent
revision with sector write ownership/ACK/error semantics, recovery
and atomic metadata updates. Do not modify the immutable v1 format
or enable raw/physical media writes merely to demonstrate a shell.

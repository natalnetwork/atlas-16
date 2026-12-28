# M5-APP2d1 — resident cursor ROM compression

Keep cursor behavior and the standard combined ROM unchanged by
default. Opt-in `--cursor-compact` requires `--desktop-cursor`.
The original sprite tile has 128 packed words; its unchanged
bitmap permits 60 consecutive equal-word runs. Generate only
literal word, positive run length and trusted return address for
each run; a shared native loop writes and immediately reads back
each word exactly once in ascending 0x7000..0x707F order.
The cursor remains disabled throughout upload and is prepared only
after all writes/readbacks succeed. A mismatch immediately exits
via the original failed path, restoring full BANK_CTRL, no later
tile write or publication. Unsupported capability changes nothing.
No altered tile data, no additional device or instruction opcode.

Scratch reuse is serialized: 14089/90 are previous x/y when the
cursor is visible, but are unobserved before initialization
publishes the next visible move (14091=0); use as word pointer and
run count. Existing 14093 shape continuation is dead after completed
desktop draw, reused as trusted cursor-run return only during
initialization. No new RAM/MMIO reservation or concurrent reentrancy.
The upload is not time-critical; cursor is hidden until complete.
The bank pointer reaches 0x7080 only after the final verified word
and does not write there.

## Verification
- 131 actual assembled legacy/compact equivalent cases: success,
  two unsupported capabilities, injected readback mismatch at each
  of 128 word offsets; exact same ordered writes, accepted
  descriptor and commits, status and complete bank restoration.
  Isolated ROM with test return: 1,528 -> 887 words, saves 641.
- Existing cursor guest regression and actual assembled full pointer
  shell FreeSans opt-in cursor compact: Disk action, drag cancellation,
  X close and Esc via acknowledged TEXT, unchanged tile data, no text
  MMIO reads.
- Measured exact combined full profile using pinned FreeSans:
  default 31,251 unchanged SHA256 hex
  61eec57aea55ffd5db9507fac5c4430b9ad46727ff3ebd2dc35ef53e0229c69d;
  opt-in compact cursor 30,610 hash
  8d7f9d264a79477e1a942fe74f48d528cd79961324affb35cbfd916ff7c110d2.
  Free words 2,158 vs 1,517; arithmetically 57 left if isolated
  2,101-word ATX3 appended, still no integration/renderer budget.
  RAM ownership and complete combined RTL/physical fit remain separate.

```sh
python Tools/test_atlas_cursor_compact.py
python Tools/test_atlas_desktop_cursor_guest.py
python Tools/test_atlas_desktop_cursor_rtl.py cursor-compact-rtl --compact
python Tools/test_atlas_desktop_pointer_shell.py --cursor --compact --cursor-compact --font /path/to/FreeSans.ttf
python Tools/report_atlas_rom_budget.py --font /path/to/FreeSans.ttf
```

At this checkpoint the full compact cursor RTL/DDR/video regression
has been launched but is not yet a completed result. The opt-in source
is justified by the exhaustive assembled-CPU readback and pointer shell
tests above; do not treat it as a new board-qualified ROM.

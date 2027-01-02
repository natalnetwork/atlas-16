# AtlasDB 0.1 – native relational learning prototype

A real ATX3 application compiled from Atlas BASIC, using the existing
ROM TEXT/GUI event and widget API. Not SQL, a full database engine,
nor yet a persistent application. No FPGA, ROM, ABI or hardware
changes. One common program for both frontends.

Two fixed tables each have primary keys 1..3 (slot identity).
Parent has one signed integer value (-999..999); Child has its own
signed integer value, one foreign key (required, parent 1..3).
Only existing parent keys are valid; deleting a parent is restricted
while any child references it. Deleting a child clears both value
and relation; deleting a parent clears the slot. Updating a parent
immediately changes the joined value displayed for its children.

Storage: three arrays of three words starting after the 6-word
formatter scratch: V (0 absent, otherwise literal+1000),
W (signed child value), F (0 absent, otherwise parent key 1..3).
Thus absent and literal zero remain distinct. Rows with F=0 are
canonicalized on removal; the F field itself is the child presence
indicator. No extra stored copy of joined parent value.

T / GUI Table button changes active table and selects row 1.
N/P change row (bounded). E edits value, Enter commits.
R on child selects a parent key 1–3 (the candidate may be replaced
before Enter); existing reference survives an absent parent refusal;
a valid R creates a zero-valued child if absent. E on an absent
child is refused because a valid key must be chosen first.
D deletes selected row, Q cancels a pending edit. Numeric overflow
cannot commit. F1 switches frontend via the existing ROM; Esc
exits. Main value line in Child is value, FK, joined parent value;
EMPTY with zero represents an absent row, not stored literal zero.
Actual GUI is a first functional form, not an office-suite design.

The exact final DB.BAS compiles with compact bounds to 1,016
instructions (4,088 bytes) and SHA-256
8852b2bdf64fcb21de8471b0c6bc0322bf2163ecef7b79ed7decabe6ee3d92eb.
The image is very close to the historical ATX3 capacity (1,018);
a broader query engine will need shared library optimization or
separate application facilities, not an enlarged unvalidated image.

The offline DB test kit preserves all 94 entries of the Sheet 0.1
kit, changes only the embedded disk and start instructions and
adds the DB files. ROM and emulator source unchanged. Exact ZIP
SHA-256 a140fef351c8a702a605d4875af3c0ddc90b55d8eac1f6b4b579bad96694b361.
Actual bundled JS core verifies parent/child create/edit/delete,
missing FK rejection, restrictive deletion, live join after parent
modification, GUI click, actual displayed values (front surface
commit observed), F1 and close. 16,313,461 runtime CPU steps,
original disk unchanged, no unmodeled accesses. The 854x480
screenshot is the actual native surface. The native form is
intentionally limited. CSV import/export, selection/filter
operators, general schema, durable application save/open,
office UI and actual hardware acceptance remain outstanding.

## Host exchange (DBX1)
For a supplied coherent committed snapshot of the exact image only,
decode 64 locals plus 79 memory words; check the pinned literal
pool and ranges, reject a dangling FK or a nonzero value in an
absent child. This checks structure, not origin or capture
authorization. The pure model supports optional Parent/Child
records with fixed keys and a typed inner-join query filtered
by parent ID and/or child value bounds.

ADB1 provisional internal image: eight-byte header
(ADB1, u16 version 1, counts 3 and 3), then three six-byte
little-endian records (encoded parent u16, child value i16,
child foreign key u16). Exactly 26 bytes, canonical absent child
and parent representations, no authentication claim.
CSV export is two ordinary numeric-only sheets (comma/CRLF):
PARENT.CSV id,value and CHILD.CSV id,parent_id,value.
Import bounds each file to 512 bytes, permits UTF-8 BOM and
LF/CRLF, canonical integer fields only, rejects duplicate/
invalid PKs, malformed headers/records and unknown FK. No
formulas, external references or arbitrary text field handling.
No ODB, SQL, physical media operation, or guest file API.

Actual native active state and independent AppMachine agree.
1,000 seeded model binary/CSV roundtrips and independently
computed filtered joins, malformed state/header/range/FK/CSV
rejected, canonical absence distinct from literal zero.
Real C durable file service on regular-file fixtures stores
DATA.ADB, PARENT.CSV, CHILD.CSV (three exact commits, duplicate
COMMIT idempotent, prior generation retained); invalid input
produces no valid model or new file. This is the trusted offline
test integration, not user-visible save/open on the Atlas.

Real CPU tests on final exact image: native function oracle 62
events/5,373,332 instructions; real four-state CPU RTL 62
events/5,467,371 retires; actual synchronous banked CPU/bridge/
window 62 events/12,061,144 clocks/5,909,182 retires, 9,869
external reads and 14,617 writes. Reproducible commands:
`python3 Tools/test_atx3_native_event_rtl.py --app-db`;
`python3 Tools/test_atx3_banked_rtl.py --db-only`.
No fail-stop injection in this specific DB fixture, despite
the generic banked testbench banner.

## AtlasDB 0.2 native foreign-key navigation (separate executable)
Use `RUN DB2.ATX` in the new kit. J from the selected Parent
finds the lowest Child slot that references that parent. J from
the selected Child finds the next higher slot with the same
foreign key, skipping unrelated rows. A nonmatching or absent
foreign key leaves the selection and data unchanged, and displays
NO MATCH. The search is bounded to three records and never wraps.
Other CRUD and TEXT/GUI behavior unchanged. The 0.1 executable
is retained, not silently replaced. The compact formatter provides
code capacity at the documented runtime-price tradeoff.

The 0.2 image exactly fills the 4,096-byte ATX3 capacity
(1,018 instructions); SHA-256
160a86658e44b5ea1a449d5d78ee8baca30d8190fba9fd14f5f080b7e7761b16.
Both exact DB image hashes have separate verified literal pools
and state lengths in the offline exchange decoder. Same data
schema and CSV format; DB2 has 64 locals + 85 memory words.
Actual native DBX1 snapshot from DB2 query, foreign keys and
CSV roundtrip verified; no guest storage API is implied.

The exact DB 0.2 ZIP SHA-256
eeb48f29112632f6dc760b0db4382a3919c9161b862e80b6552b0ee33d70528e
preserves all 95 previous disk entries, adds DB2.ATX and new
PC compiler sources; emulator and ROM bytes unchanged. The
actual packaged JS core tests J skipping an unrelated Child,
NO MATCH and unchanged data, TEXT/GUI, actual front-buffer
glyphs for the error and value/FK/parent value, and exit.
14,118,869 runtime CPU steps; no unmodeled accesses or disk
writes. The GUI Table button is below the error row, so the
native no-match text is visible. First DB 0.1 form could visually
overlap errors; 0.2 corrects this without replacing the old
test image. No arbitrary queries, physical or browser DOM test.

Final exact image: native CRUD 62 events/7,024,188 instructions,
query 46 events/5,513,502 instructions. Independent four-state
CPU RTL both fixtures: 108 events/12,725,412 retires. Banked
synchronous query: 46 events/12,177,095 clocks/5,996,835 retires,
7,510 external reads and 10,990 writes (no injected fault in
this DB fixture). Reproducible commands:
`python3 Tools/test_atx3_native_event_rtl.py --app-db-query`,
`python3 Tools/test_atx3_banked_rtl.py --db-query`.

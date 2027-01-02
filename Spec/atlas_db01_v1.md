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

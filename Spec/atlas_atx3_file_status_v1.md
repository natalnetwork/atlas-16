# DOS2aa: owner-scoped read-only file status (experimental)

## Purpose

An application must be able to distinguish an accepted write from a local
denial, an open transaction from a verified terminal result, and discover
the latest error details. SYS46 pops an index and pushes one unsigned
16-bit field from the same native retained record used by SYS43/44/45.
Neither this service nor the app can create a transport request, write
or release a transaction, change offsets, or expose private storage
authorization. Pinned exact preceding DOS2z ROM; opt-in only.

| Index | Value |
|---:|---|
| 0 | Native state: 0 idle/terminal, 2 open |
| 1 | Last result class: 0 none, 1 verified host reply, 2 local denial |
| 2 | Native status code (0 OK, 46 INVALID_REQUEST, etc.) |
| 3 | Last verified terminal outcome: 0 none, 1 committed, 2 unchanged |
| 4–5 | Native cumulative byte position, low/high |
| 6–7 | Declared byte total, low/high |
| 8–9 | Diagnostic LBA, low/high (all ones means no specific LBA) |
| 10 | Diagnostic phase (low byte) and attempt count (high byte) |
| 11 | Diagnostic errno |

A local denial after a completed transaction does not erase the previous
verified terminal outcome or its diagnostic fields; the result class and
status identify the most recent request. Subsequent valid BEGIN and owner
revoke clear the old record. Pending/uncertain transitions are not valid
app query states. Fail-stop recovery is still a trusted supervisor task,
not an application retry mechanism.

Use only real KEY/ACTION event scope with installed current owner and
mode, no pending transfer, no staged payload and verified existing
owner grant. Verify the retained owner/current mode where nonzero; with
no retained owner require state/mode zero. Reject negative indices,
indices above 11, START, foreign owner/mode, missing grant, pending and
fenced state as ordinary VM event denial. The app supplies only the field
index, and all addresses are static per-field targets.

## Reproduction plan

1. Prior DOS2z loader must reject SYS46 (observed red). Build exact opt-in
   candidate; model real native VM with fixture retained records, query all
   12 fields from legitimate state and verify heap results and unchanged
   kernel record. Denied events preserve the original app state.
2. Reject compiled omissions of retained owner, mode and grant checks.
3. Actual applications using the same synchronous CPU/banked ROM, grant
   and C-peer write must evaluate all fields before BEGIN, after each
   CHUNK, and after terminal success or verified storage error; any
   mismatch causes VM failure and no event commit. No host-generated
   answer or injected private guest state. Query and denied control
   request do not produce an extra wire request.
4. Re-run preceding BEGIN/SAVE and representative STREAM on the same ROM,
   report real retired instruction deltas and common ROM budget.
5. The query remains private to candidate; no physical SD/USB/FAT32,
   production HPS/ARM or public SDK/FPGA qualification.

## Evidence

Exact ROM `9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b`.
Common 24,174 words (402 free): +285 versus DOS2z, bank 7 unchanged.
13 actual native VM-model cases, including all 12 field values, foreign
owner/mode, bad index, absent grant, pending/fenced, and START denial.
All three compiling owner/mode/grant omission mutations were detected.

Three same-CPU/actual C-peer native app cases (successful commit, blocked
write, read timeout) evaluate 12 fields at five separate events each
(180 runtime comparisons), and issue only the preceding 15 exact file
protocol exchanges. The last event queries terminal status and deliberately
attempts a locally denied control operation to demonstrate no extra
transfer. For errors the previous image is unchanged and the code,
outcome, LBA, phase, attempts and errno were validated by the app itself.
Explicit corruption/revocation remains covered by DOS2z. No physical
media. Representative stream without queries: 1,013,783 retired model
instructions vs 1,013,627 (+156, 0.0154%); same wire bytes. Six preceding
SAVE cases exactly retain their measured post-key retirements and results.
The query service does not yet format or display the user-facing dialog.
All 14 preceding BEGIN cases also have identical measured post-key
retirements, wire and verdict on the new ROM. The 156 extra retired
instructions above include earlier VM dispatch; the narrower BEGIN and
SAVE windows do not include the VM event itself.

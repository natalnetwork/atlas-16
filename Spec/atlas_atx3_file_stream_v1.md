# DOS2z: explicit, bounded native application streaming (experimental)

## Goal and constraints

Complete a larger file from multiple actual native ATX3 key/action events.
Reuse the existing SYS43 protected BEGIN, its native transaction record, the
independently offered grant echo and the actual AFSB/C durable supervisor.
The experiment is opt-in and pins the exact DOS2y ROM. The default profile,
SYS43 and SYS44 must retain their behavior. Synthetic regular images only:
no physical media or public SDK/ARM/board acceptance.

## Protocol

SYS45 consumes the existing checked application heap descriptor (byte count
1..512). The staging copy is immutable; its first little-endian word selects
CHUNK (2, with 1..510 bytes), COMMIT (4, exactly two bytes) or ABORT (5,
exactly two bytes). The app cannot supply a transaction ID, boot/epoch,
owner, file offset, grant or wire data. Only a valid retained BEGIN transaction
allows a subsequent transfer. On submission recheck the owner, mode, native
transaction, exact bounded cumulative position, independent grant, stage
marker and bank/IRQ restoration. Use unsigned 32-bit byte counters up to the
existing 4 MiB protocol bound. Refuse an overrun or early commit locally
without a transport request, allowing the app to send valid data or abort.
An operation with no current transaction is also a local denial, including
when a terminal receipt from an earlier file is still retained.

A CHUNK success must echo exactly the native transaction, name, total length
and expected cumulative position. Update position only after validation;
scrub the stage and return in the open state. COMMIT/ABORT terminal reply
retains outcome and receipt; release automatically, and allow teardown only
once a verified RELEASE response is received. On a missing/corrupt reply
or contradictory grant/identity/receipt, fence and keep the context for
independent host reconciliation; never retry implicitly. No transfer or
owner teardown on uncertainty.

Kernel state additions: RAM 3707–3708 position (little-endian), 3709–3710
expected end. Clear on cold boot, owner revoke and next BEGIN; pending end
cleared at every completed event. Existing receipt/diagnostics 3682–3706
and 3720–3731 remain. Bank 7 owns the cold path through known gate
roles 20/21; callback/return targets are never app supplied.

## Acceptance and test plan

1. Observe the prior native loader rejecting SYS45 (red). Exercise actual
   app START and subsequent genuine key event, immutable copy, render, grant
   and actual CPU/MMIO to the same compiled C persistent-image service.
2. Prove exact wire descriptor and replies, byte contents and retained prior
   generation for two unequal chunks and maximum chunks, and count events
   and retirements. Exercise explicit ABORT, early COMMIT, overrun and
   missing/released transaction without a host request.
3. Inject corrupt CHUNK/COMMIT replies; prove fencing, no repeat or unverified
   teardown and reconcile actual committed image with the host if necessary.
4. Exercise unsigned 16-bit carry into the high position word. Verify receipt
   consistency and all preceding BEGIN/SAVE outcomes. Negative case after
   release is expected to deny locally, not trap on retained evidence.
5. Record exact ROM hash, common/bank words and test reports. Scope stays
   opt-in, no physical board/SD/USB/FAT32 acceptance.

## Verified scope and reproduction

ROM SHA-256 `5104d677ad0daad6947976e74ae7f9f97f3b1ad17e9fcf74298c3cea30f471b9`.
23,889 common words (687 free), bank 7 uses 6,399 words. Prior loader
rejects SYS45; the original first implementation trapped a valid new
local denial after RELEASE, which is now a verified local denial without
a host request. Execute `Tools/test_atlas_atx3_file_stream.py` with
`--font` and `--iverilog-root`; default excludes the explicit slow
`--case carry-64k`. See machine-readable reports for actual tests, not
claims of physical media operation.

Native integration: 16 scenarios, 69 actual wire exchanges (exact request
and response contents); 515 and 1,020 bytes committed, explicit ABORT,
early COMMIT, overrun, invalid operation or length, before/after
transaction denied locally, corrupt CHUNK/COMMIT/RELEASE and grant revoked
between events. Four real C-backend fault configurations (blocked read,
blocked write, read timeout, write timeout) returned verified UNCHANGED,
retained LBA3/phase/attempt/errno/affected-name diagnostics in kernel RAM,
never changed the image; both timeout cases stop after three attempts.
Terminal committed receipt (generation/sectors/digest), stage scrub and
retained position separately rechecked. Previous SYS43 (14 tests) and
SYS44 (6 tests) pass on this ROM; 12 independent C store tests pass.

1,095 isolated actual assembled unsigned position arithmetic cases:
718 accepted, 377 rejected. Mutations omitting carry or total bound both
fail. This includes the 65,536 transition and 4 MiB boundary. A complete
larger-file RTL run is a longer test; no claim of end-to-end 64 KiB or
4 MiB guest storage until measured. Normal two-block 515-byte case
1,013,627 retired model instructions; 1,020-byte case 1,439,159. These
include app processing and full text render each event; this cold-path
cost is a future optimization target, not a physical throughput result.

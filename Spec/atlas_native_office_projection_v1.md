# OfficeStateN1 – native isolated exact identity and cold typed projection

This is a test-only native candidate, not linked into R12 or its
physical hardware/boot image. It deliberately does not implement
a public SAVE request or HPS authorization. The actual freeze,
owner/version and exclusivity gate must be supplied by an
independently authenticated native caller; fixture values below
do not create such a caller. The current Writer capture protocol
remains unchanged.

## Exact split-code proof

The isolated proof checks the actual native loader's copied
code (not staging RAM), starting with the exact 12-word ATX3
header and loader-valid bit. Code word index i maps to
14752+i for i<1632 and 2368+i-1632 thereafter; no out-of-image
read. Three exact reviewed executable SHAs already pinned by
AppStateC1. No generic address, CRC-only proof, name check,
comparison based on a guest-supplied hash, or writes.

For words expected to equal constant v, OR of all members == v
and AND == v establish every bit of every member equals v.
Zero requires only OR, all-ones only AND; direct equality is
used for small groups. High words compare via one's complement.
Actual native loader executes on real four-state synchronous
CPU, checks full split copy, staging is subsequently poisoned.
All single low-bit code-word mutations, selected high-bit and
boundary mutations, valid other app images, loader withdrawal
and irrelevant stale unused tail exercised. Both drop-OR and
drop-AND compiling RTL mutants caught.

| Profile | Image words | Cases | Proof ROM words | Successful code reads | Retires |
|---|---:|---:|---:|---:|---:|
| Sheet | 2,044 | 2,059 | 8,162 | 3,215 | 8,162 |
| DB 0.1 | 2,044 | 2,059 | 8,268 | 3,093 | 8,268 |
| DB 0.2 | 2,048 | 2,062 | 8,322 | 3,091 | 8,322 |

6,180 cases total; three actual loaded images per target profile.
These ROM figures explicitly prevent naïve production overlay
integration: DB proofs independently exceed one 8,192-word page,
Sheet would leave only 30 words before adding a gate. Do not
assume larger available ROM or widen any hardware maps. A shared
authenticated loader receipt with exact code immutability or a
reused verified hash route under an explicit owner gate needs
separate architectural proof before production. The measured
grouped proof is a useful independent exact oracle, not practical
general app placement.

## Cold projection candidate

One pinned profile per isolated linked fixture. Check exact code
before and after copying. With trusted frozen version, current
owner, loader/event success, mode and active bank independently
agreed, select only actual committed state bank 208/209 with
write-protect asserted. Verify selection and restore original.
Read only fixed profile memory range word 70..(64+heap-1).
No local VM work copy, locals, formatter scratch, other bank
or external write. Output exactly the corresponding projected
state words in 512-word local staging, zero first 70 and tail.
Existing typed decoder ignores those discarded scratch/locals;
actual complete state and projected canonical ASH1/ADB1 agree.
Ready marker published last only after rechecking context,
complete projection, exact image and original selector restore.
Prior busy marker retains prior metadata/words. Changed owner,
mode/version/bank, changed executable during capture or invalid
source scrub marker/metadata and output. Actual delayed bank read
fault fail-stops before ready; restore readback failure may
fail-stop with marker zero. No real HPS consumer or ACK path.

Actual synchronous CPU/real bridge/window with delayed synthetic
backing runs native events first (actual independent bank state
and full frame verified), then poisoned work state and cold
capture. 50 ordinary event retirements exactly match original
native event path (12/19/19). 13 successful captures, 6,656
projected staging words validated. Negative cases per profile:
bad owner admission, mid-copy code drift, prior busy marker,
coherent changed owner, changed bank, version drift and actual
injected backend read fault. Seven compiling RTL weakenings
caught (drop WP/postproof/restore, copy scratch, drop owner/
bank/version rechecks). No physical DDR test.

| Profile | Event count | Clocks | Retires | Projection retires | Isolated ROM words |
|---|---:|---:|---:|---:|---:|
| Sheet | 12 | 16,577,229 | 8,239,148 | 196,277 | 10,849 |
| DB 0.1 | 19 | 4,860,619 | 2,389,994 | 245,349 | 10,955 |
| DB 0.2 | 19 | 6,215,037 | 3,066,063 | 247,273 | 11,009 |

Clocks/retirements are simulation aggregate including native
events/fault cases. No physical MHz, capture latency or fit claim.

## Actual end-to-end fixture

Read exact successful RTL dumps (typed metadata and projected
words; test owner 77, monotonic versions, matching mode/bank).
Verify projected words against independent complete native
state and codec. Three final projected states go through real
C typed conversion, owner/generation capture, sealed digest
and durable FWR in disposable regular-file stores on x86 and
actual ARMv7 Cortex-A9 QEMU. The test-only process fixture
requires the actual durable capture-idle check and observed
current store receipt before opening capture. Pre-bind,
wrong owner, mismatched code or nonidle capture denied.
Exact 33 host/ARM response frames and final AtlasFS image bytes
match; image SHA
e72f9b23fdaf36f17ea092c0ab6b173f6266e842a664bcc3cd8512afefa8cfab.
Original generation retained. The test-only stdio command is
not production wire, access permission or native SAVE API.

Reproduce:
- Tools/test_atlas_native_office_identity.py --profile sheet|db|db2 --iverilog-root PATH
- Tools/test_atlas_native_office_projection.py --profile sheet|db|db2 --iverilog-root PATH --dump PATH
- Tools/test_atlas_office_projection_store.py three dump paths
- Tools/test_atlas_office_projection_store_arm.py three dump paths,
  --arm-root PATH --arm-crypto PATH --qemu PATH

No board, real media access, physical timing or production
hardware/ROM modification. App Save/Open still depends on
fitting protected loader identity, authenticated transport and
native command integration.

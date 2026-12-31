# DOS2w: real native application BEGIN through AFSB and C supervisor

Explicit opt-in on DOS2u ROM plus isolated DOS2v read-only grant echo.
One actual synchronous Hack+ CPU, validated IR2 instruction overlay,
native app code load/START/KEY, protected app state/frame banks, real
scheduled text renderer, native owner publication, actual AFSB bridge
and native C durable supervisor all run in one fixture. Bounded app
DDR and accepting text MMIO are simulated. The original executable file
and immutable mount metadata proof are fixture inputs; actual native
owner is issued by START and live publication follows accepted initial
text render. No fixture typed descriptor, boot/epoch, ARM or app heap
injection. The host offer is a coherent CPU-domain test input derived
from the actual C bind result, independently of app bytes. Production
HPS crossing/witness, real board, public ABI and real media remain open.

## Handoff and retained transaction

The protected, locally prepared BEGIN from SYS43 (MARK3/JOB1/TYPE2)
can now be consumed at the real completed-render boundary. Before
reading any grant echo, check the exact native scope. Read status
and owner, then six boot/epoch words. Read all six again, then
status/owner again. The isolated echo block is only exposed during
the fixed common instruction span, pure reads, actual app owner
proof and prepared job. The fixture aperture 0x66d0..0x66d7 does
not reserve production addresses. Missing echo leaves the job
unarmed; a changed/foreign/inconsistent echo or prepared descriptor
fails closed and clears the partial echo. Check the original immutable
stage against the typed descriptor (operation, flags, total, name,
digest); recheck owner, mode, state bank and IRQ before dispatch.

Native retained transaction fields are RAM3659..3681:

| RAM | Function |
|---|---|
| 3659 | state 0 none, 1 submitted/unresolved, 2 verified staging, 3 uncertain |
| 3660,3661 | native owner, mode |
| 3662..3665,3666..3667 | boot and grant epoch echo from independent offer |
| 3668..3669 | transaction ID returned by verified C peer |
| 3670..3671 | expected byte length |
| 3672..3679 | exact canonical filename |
| 3680,3681 | local result 0 none/1 verified/2 local denial/3 unresolved; C code |

Publish state1 before ARM and call the existing DOS2K transport with
CRC and actual independently armed AFSB identity. It scrubs its
transient descriptor and staging on completion. Result1 means a
verified wire answer, NOT a successful disk write. For BEGIN success,
recheck exact op, boot/epoch/owner, staging state, nonzero transaction,
zero accepted size, total and name. Store native transaction ID and
publish state2 after wiping the original staged envelope. A verified
empty C error such as EXISTS retains a status but no opened transaction.
Any uncertain or additional receipt-binding failure retains state3
and original context and traps, never implicitly retrying. A local
pre-transport deny cannot pretend to hold a transaction. Native
teardown, mode change, BASIC phase and desktop staging cannot silently
discard an outstanding transaction. The new state is preserved until
future explicit CHUNK/COMMIT/ABORT/RELEASE. Test cleanup may separately
revoke the host; this is not proof of native release or physical
recovery. No file is written by BEGIN; all synthetic store images
remain identical to their initial contents during this experiment.

## Qualification

Use the actual native app and genuine atlas_sup_bind / AFSB C-peer
pump. Compare exact canonical AFW1 request bytes independently, exact
AFR1 answer, native retained identity and actual data. Confirm absence
of requests when no qualified echo exists. Inject loss during read,
descriptor modification and verified-receipt binding error independently
of ordinary C failure, plus denied exit/mode change and corrupted
transport response. The temporary transport aperture and independent
host offer are test fixtures; the real board still requires coherent
CDC, authenticated owner/mount witness, reset/uncertainty recovery
and media qualification.

## Results (final candidate)

ROM SHA-256 5413c4251cc87d2d93294f204fda8fc73171d4fbe5f4c9f0412fcbd0aa36c1cd,
24,490 common words, 86 free. All 14 actual same-core AFSB/C-peer
scenarios passed: new/replace and existing-file verified C error,
absent/foreign owner/lease/boot offers, echo loss, descriptor mutation,
revoke during echo, corrupted wire receipt, separately corrupted
retained name before receipt binding, and blocked app exit/mode change
while a verified transaction remains. Normal successful render plus
BEGIN round trip uses 118,200 CPU retirements, 282 request words and
62 response words; no physical write or claim of full native save.
Seven independently compiling omissions rejected. All 1,690 loader
cases (241 accepted), seven START events and 553,694 START retirements
are preserved (cold loader +10 per invocation including the new
transaction guards). Generic stage 16 outcomes same (+250 retires
total), typed local BEGIN 24 outcomes same (+1,228 retires total).
All 43 desktop scene cases identical writes/selector/IRQ outcome,
+6 retires each for transaction guard. Old six C-peer frames/images
unchanged, +6 retirements per native operation (timer placement changes
some modeled sleep details). See machine-readable ledger. The common
ROM now needs recovery before adding the full transaction lifecycle.

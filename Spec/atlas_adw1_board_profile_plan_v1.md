# Planned ADW1 board profile (not a qualified bitstream)

The current R8 evidence is for the prior AFSM profile only. Do not
reuse its fit/timing/CDC sign-off for the document profile.

## Exact identities and source-only component
- Exact native document ROM SHA-256:
  e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7.
- Exact Writer SHA-256:
  b9eb5798333e3605aa775866e546ec76a5bc91cdb3ed0bb5448cec801af7ab35.
- `atlas_native_doc_hps_service.sv` combines the three actual windows,
  actual CPU-retired document monitor, coherent HPS-local context and
  synchronized ADW1 CPU-side drain. Requires independent trusted
  loader, exclusive code protection, native owner and host privilege.
- AFSB and AFGE remain unchanged at their prior relative addresses;
  ADW1 proposal 0x40900 / 128 bytes was collision checked against the
  actual R8 four map views; no physical access is authorized by this.
- Keep existing default `file_candidate` hierarchy and prior ROM
  identity unchanged. New mutually exclusive document opt-in
  elaboration branch prevents accidental enable in prior release.
  No new GPIO or pin functions.

## Integration gates in order
1. Add separate document profile option to `atlas16_top`, only valid
   with the existing eight-page authenticated overlay/selector
   configuration. Own all three relative port bundles; disabled
   outputs zero. Preserve existing legacy hierarchy and default gates.
2. Connect independent native owner qualification from actual retired
   kernel state. Verify exact owner/version/page addresses against
   the actual linked ROM; service/echo scopes of the document path
   come only from the new document monitor. Writer executable memory
   must have exclusively CPU-local write access; inspect all possible
   write paths, and ensure the actual exact-code monitor invalidates
   on changes. Never tie an unknown code-protection signal high in a
   physical profile merely because the test fixture did.
3. Parameterize the separate loader/service authority for the exact
   new ROM digest, never allow a guest or raw HPS field to select it.
   Verify complete readback + fresh trusted edge while the CPU held.
   Ensure actual AFSM owner withdrawal and recovery hold until coherent
   AFSB, AFGE and both ADW1 drains; reset-generation proof retained
   and monotonic in the privileged driver. Observe CPU drain via
   the HPS 2FF output and separately review its metastability path.
4. Derive a separate Qsys source (no changes to the prior R8 package),
   add the 32-word ADW1 relative conduit and shared reset/clock to
   the exact proposed aperture, no enabled physical guest access.
   Inspect actual generated .sopcinfo, HDL/QIP and reset metadata;
   verify all prior apertures and HPS handoff again. Only then derive
   a separate board Map/Fit/STA/CDC package. Test actual tool output;
   no synthesis waivers or arbitrary timing exceptions.
5. Privileged HPS driver: ordered aligned full-width access,
   bounded waits, kernel-restricted mapping, no /dev/mem or general
   MMIO API, single owner lifetime, independent code identity/boot/
   reset-generation/owner proof and protected drain observations.
   Driver must hold the withdrawal gate during durable journal
   release. Reject uncertain GO/ACK; no write replay or automatic
   formatting. Actual board debug transport and UI remain separate.
6. Only after qualified hardware review and separately authorized
   user board test: temporary RAM-only/disposable regular-image
   exercise; successful native application save and fault tests,
   followed by controlled FAT32/USB read/write and persistence tests.
   No writing the original boot SD or raw block devices.

## DOS2bu source top route
The actual `atlas16_top` now has two mutually exclusive opt-in routes.
Default/document-off keeps the original `file_candidate` hierarchy and
PC parameters. Document-on requires exact eight-page overlay selector and
file service; unknown document option values or incompatible configuration
fail closed. New `file_document_candidate` alone exposes relative ADW1
and WNS1 capability; no legacy native service scope is connected to that
route. ROM digest qualification still requires fresh external proof and
complete readback; document code protection is an independent explicit
authority input. No physical shell enables it yet.

Seven actual top route cases and four compiling routing mutations
verified with Icarus using the temporary simulation-only equivalent
6-bit pure-store port alias (workaround for pre-existing compiler
assertion). The prior actual legacy full-top fixture also passes
271,798 checks with the same temporary alias. Production CPU source,
prior route hierarchy and R8 package bytes are unchanged.

## DOS2bv actual hardware code guard
A CPU-local RAM write filter now locks the exact Writer executable
word range 14752..16231 on the actual admitted retired document-gate
store (RAM[3526] = 10), before the native exact-code comparison.
Ordinary loading before the gate is unaffected. Any attempted retired
local code write while locked is blocked on that edge and latches
code fault; scope/owner authorization is revoked. Neither clearing
the guest gate word nor a partial CPU reset unlocks it. Explicit
independent owner withdrawal plus inactive actual grant and mailbox
(or coordinated reset) clears the lock. The monitor requires the
actual lock in addition to independently trusted ROM and host policy.
Only the document top selects this guard on the sole CPU-local RAM
write port; legacy routes are pass-through.

Actual synthetic full-top CPU attempted a code store after the gate:
old code word remained identical, readback unchanged and owner/grant
revoked (270,402 checks). Compiling mutant removing the actual RAM
write filter failed the precise readback assertion. The exact native
four-case RTL/C suite and three trust-denial cases still pass.

## DOS2bw/bx — actual authority and separate source shell

The board service selects the fixed document ROM SHA only when
`DOCUMENT_PROFILE=1`; unknown profiles are disabled, and default
AFSM v1 continues to use the exact legacy digest and two ports.
AFSM v2 preserves registers 0–17, reports version 2 at index 1 and adds
read-only word 18 (bit 0 ADW1 HPS-side drain, bit 1 synchronized ADW1
CPU-side drain, bit 2 composite document drain, bit 3 actual local code
fault; other bits zero). Both independent admission points require
AFSB+AFGE and all three document drain observations. A code fault
withdraws the owner immediately without suppressing the privileged
diagnostic manager. A late drain or cleared fault cannot resurrect an
old owner; require a new durable lease.

The actual independent guard and AFSM v2 passed 95 directed assertions
and nine compiling mutations were rejected. Legacy independent guard
(42 assertions + 12 mutations), AFSM v1 (259 assertions + 21 mutations)
and full grouped identity comparisons (1,440 + 393,216 assertions,
four mutations) still pass. The exact document ROM passed actual
CPU/top/board-service RTL readback and boot (180,228 typed operations,
5,322,432 assertions, 102 CPU retirements). This uses a device-side
conduit fixture, not generated Qsys or real HPS. The separate complete legacy ROM, independently hash-consistent but
not the new pin, also completed all 180,228 typed operations and
5,322,428 assertions, with zero CPU retirements, no ROM trust and no
owner authorization. This proves correct-image boot versus exact
wrong-image hold at the device-side RTL boundary.

`Tools/prepare_file_document_board.py` derives a separate source-only
DE10-Nano shell and the ADW1 Qsys source. All legacy external pin
bindings are preserved. FILE_DOCUMENT_CANDIDATE and both trusted
DOCUMENT_PROFILE parameters are explicitly 1 only in the new shell.
The board service's fixed-ROM trust is the sole source of
FILE_DOC_CODE_PROTECTED; the actual CPU-local guard enforces the lock.
ADW1, AFSM, AFSB and AFGE share CLOCK_50; ADW1 reset joins the board
services-reset gate. The actual independent drain/status outputs connect
to both board service and AFSM, never directly from HPS staging.
Actual RTL shell elaborated with synthetic named Qsys, no port width
warnings; ten wiring mutants rejected. Existing R8 is not superseded.

## DOS2by — C AFSM v2 relative client

A separate `atlas_file_admin_open_document` entry accepts version 2
only, no downgrade. The legacy entry accepts version 1 only. Before
publishing management or an opaque real C owner plan, the document
client independently reads all ADW drain bits. It refuses to stage a
code-faulted owner, checks the plan and all three drains again before
START_OWNER, and refuses potentially stale observed owner identity.
STOP_OWNER and STOP_MANAGER must observe all drains within a bounded
poll count; faulted status, unknown reserved bits and ambiguous command
write fence the client. STOP_ALL remains a hold, never eject/durability
proof. A code fault does not prevent explicit safe withdrawal.

Actual AFSM v2 device-side RTL and the real managed C opaque plan
from a durable regular-image journal were exercised in separate
simulated CPU and AFSM harnesses. The actual document AFSM admits the
plan only after all three document drains; code-faulted readback and
owner withdrawal are covered. Legacy v1 client mutation regression
remains passing (eight compiled defects rejected); seven additional
compiled AFSM v2 client defects were independently rejected.
Physical kernel-restricted I/O and durable reset-generation witness
remain separate; this is a bounded relative user/kernel-client
contract, not a Linux MMIO driver.

## DOS2bz — generated evidence reader and package (source only)

The combined independent XML/top-HDL/QIP reader now supports explicit
`--document`, distinct from `--admin`. Checks both fixed admin and ADW1
component identities/roles, all four translated map views, exactly one
master connection for each, both shared reset paths, complete new
conduit binding and canonical QIP custom-source inventory. Both the
dedicated reset and merged-reset serialization paths passed synthetic
fixture tests (10 + 22 rejected defects; shared reset includes the
new translators, agents and response/read-data FIFOs). No vendor TCL
is executed; unexpected serialization fails closed.

Generate a source-only ZIP with
`python Tools/package_atlas_file_document_qsys.py OUTPUT.zip`.
It reproducibly contains the Qsys source, local IP files and reviewed
board source, not a programmable project, bitstream, generated IP,
driver or fit/physical access authorization. Synthetic generation
checked success/failure archive collection, source drift and overwrite
refusal. Actual Quartus-generated Qsys evidence must be separately
reviewed, then fresh map/fit/STA/CDC and HPS authority qualified.

## DOS2ca — actual nonce-reset freshness, not durable generation

ADW1's two actual witness domains now expose separate virgin
observations. Each requires synchronized local reset release, local
transport drain and independently zero nonce high-water. Even an
accepted but denied zero-nonce transaction consumes virgin state;
an invalid HPS access while accessible also spoils host freshness.
The HPS-window staged nonce must remain zero and fault-free.
The CPU-domain observation crosses as a single-bit two-flop chain
into the HPS domain, independent of the existing drain chain.
The aggregate document-reset freshness additionally latches the
first independent owner admission, even if no GO ever runs. Owner
withdrawal, partial CPU reset and clearing fault cannot restore it;
only common reset followed by actual clock-domain recovery can.

Six clock ratios for each real CDC and window (7,659 assertions),
six compiling nonce freshness mutants and 12 actual managed service
freshness assertions with five compiling mutants passed. The service
test stops the CPU clock during common reset and requires both real
clock domains to recover before fresh proof. A direct fault injection
of the CPU observation independently prevents aggregate freshness.
These are source-only status outputs; no physical register or
kernel driver is yet qualified, and the previous Qsys-only kit
remains unchanged. The logical managed native RTL/C integration now uses the actual
aggregate rather than the previous software test fixture boolean:
all four exact linked CPU/three-port/C cases and three hardware trust
denials passed, 6,434,514 clocks, 7,098 checks and 25 witness queries.
The full prior ADW1 window/client/native regression also passed,
including eight RTL and eleven C compiling mutations. The 112 additional
fixture clocks are explicit host proof samples, not guest ROM changes.

### Privileged physical reset generation and driver contract

A volatile nonce-zero or owner-seen bit is **not** an epoch identity.
The driver must own the complete authorized configuration/reset
lifecycle: exclusive access to the exact generated LW resources
and FPGA manager/reset operations, no unrestricted MMIO mappings,
pinned generated netlist and loaded bitstream identity together with
Linux boot ID and the durable journal boot/epoch. It must observe
coordinated reset while all effects are blocked, not infer one from
idle status or a file name. After actual reset release, sample
AFSM held/initial sequence, independent actual nonce freshness and
all three drain witnesses under the same exclusive driver lifetime.
Reject if reset can occur outside that lifetime or if the boot/
configuration identity cannot be independently established.

Persist the new monotonic generation and the exact boot/profile
identity using the durable journal discipline before allowing a
managed owner. A restart, timeout, reset loss, DMA/bridge loss,
or uncertain operation closes admissions and requires a newly
observed reset and recovery; never revive a cached generation or
try the write again. The only fresh-reset output for the C lifetime
callback is the aggregate actual hardware witness bound to that
durable generation and independent withdrawal. Keep explicit
physical reset authorization and Qsys/fit/CDC qualification as
separate prerequisites. The default legacy profile and R8 evidence
do not assert this capability.

## DOS2cb — opt-in AFSM v3 lifetime diagnostics

The actual document service's HPS nonce freshness, synchronized CPU
nonce freshness and one-use composite reset freshness reach three
separate atlas16_top outputs. Legacy, invalid and disabled routes
drive zero. The separate `atlas_file_document_lifetime_board_top`
uses exactly the prior document Qsys source, exports, reset and
physical pins. Only the AFSM gets the three new signals. AFSM
`DOCUMENT_LIFETIME=1` is legal only with `DOCUMENT_PROFILE=1`;
unknown/incompatible settings block bus acceptance. Version 1 and
2 still read zero at word 19. Version 3 keeps words 0–18 unchanged and
adds read-only diagnostic word 19:

| Bit | Meaning |
|---|---|
| 0 | ADW HPS nonce fresh, actual HPS witness |
| 1 | ADW CPU nonce fresh, synchronized into HPS domain |
| 2 | Actual service composite reset freshness, consumed on owner admission |
| 3 | Owner request and pending admission absent, independent owner disabled, native owner/grant/armed idle |
| 31:4 | Reserved zero |

A write is malformed and fences AFSM. This word is not a reset token,
authorization, durable epoch, or substitute for word 18 drain state.
In particular, independent owner admission consumes bit 2 even if
no ADW query has run; STOP does not restore it.

Separate opt-in shell elaborated with synthetic named Qsys, six
binding defects rejected. Existing supplied Qsys ZIP regenerated
byte-identically. The independent v3 AFSM v2/v1 regression is 117
v3 checks, two disabled profile cases (two checks each), 11 compiled
v3 mutants, seven actual top profile cases, four existing route
mutants, 260 legacy AFSM checks and prior v2 regressions. The combined
actual held-ROM/board service/AFSM v3 top pinned-ROM test passed
180,228 typed operations, 5,322,468 checks and 130 CPU retirements:
fresh at reset and before admitted owner; owner consumes freshness,
withdrawal retains nonce-zero observations only. Different, internally
consistent legacy ROM passed 180,228 typed operations, 5,322,445
checks and zero CPU retirements. Combined 10,644,913 checks; no
generated Qsys/fitter/driver/physical qualification is implied.

## DOS2cc — bounded C v3 reader, no durable reset mint

The explicit `atlas_file_admin_open_document_lifetime` accepts v3
only, no downgrade. Requires virgin reset, actual withdrawn state
and all five individual/composite drain bits before opening. The
read-only `atlas_file_admin_observe_lifetime` returns two matching
board/document/lifetime reads; unknown bits, missing read, inconsistent
fresh composition, reappearing freshness and contradictory stable
withdrawal fence the client. A torn sample returns denied without an
output. No caller-supplied generation number is treated as authority.
Owner preflight and withdrawal readback additionally require the
v3 withdrawal bit. Actual typed AFSM and separate managed native RTL/C
owner plan exercised initial, active, stopped and failure paths;
11 compiled C v3 defects rejected. Legacy C v1/v2 and v2 mutations
regressed. The actual protected driver plus durable reset-to-journal
binding still must establish a current generation under exclusive
platform lifecycle ownership.

## DOS2cd–ce — ABR1 durable reset ledger and opt-in document service

The existing exclusively locked journal now has an optional canonical
160-byte `BOARD.ABR` sidecar. It binds a monotonically increasing ledger
generation to the actual durable journal boot, protected reset event,
kernel boot UUID, exact bitstream SHA-256, generated-map SHA-256 and
exclusive platform session. It validates an independent protected
observer on both sides of the durable publication and at every guarded
operation; the existing journal lock, canonical readback, file and
parent-directory fsync, atomic rename, and sticky failure rules apply.
A retained or ambiguous temporary record, missing/corrupt previous
record, nonadvancing boot/event, or changed platform identity does not
permit another write. The SHA is integrity evidence, not authentication
against a privileged attacker; the protected platform provider is still
required. Legacy journal/service paths are unchanged unless explicitly
selected. Initial activation checks the current actual ledger generation;
loss is permanent for the open lifetime. No actual user-space reset,
MMIO mapping or board lease is implemented by this record.

## DOS2cf — explicit external supervisor owner lifecycle adapter

The opt-in bridge connects AFSM v3, the protected independent platform
observer and the journal's real reset generation. During reset binding
it compares three independent elements: the current protected receipt,
two stable relative AFSM v3 samples proving all initial drains and
withdrawal, and the same protected receipt again. Its cached receipt is
never permitted to change; detected loss requests independent emergency
revocation once. During owner preparation the stronger composite
withdrawn gate remains mandatory; the subsequent activation follows
actual independent AFSM publication and verifies the exact live identity
on both ports. It allows only that deliberately published owner to be
live while local STOP statuses and raw ADW drains are still verified.
After native save, the close gate checks local port drain, checks the
actual composite, sends at most one typed STOP_OWNER if necessary, reads
back independent withdrawal and all drains, then permits the already
resolved durable journal record to clear. A lost STOP reply is not
reissued: the resolved record remains and the protected provider must
revoke independently. Manager and loader heartbeat/lifecycle belong to
the serialized trusted host coordinator; the bridge does not replace
that authority, map `/dev/mem`, or mint its own physical reset counter.

Test composition: two independent actual RTL simulators (pinned native
CPU/three relative file ports and v3 AFSM/authority) linked only by
observed owner identity and native drain/freshness signals; platform
reset provenance and emergency transport are explicit fixtures. Actual
full top wiring is separately tested; real Linux FPGA reset/lease,
physical Qsys map, board timing and persistent media remain unqualified.

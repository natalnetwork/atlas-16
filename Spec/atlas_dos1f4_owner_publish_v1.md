# DOS1f4b2b — native owner-bound private publication

## Scope and reproducible pins

Explicit **IR2 test-only functional and native RTL candidate**, not
SDK32, a public application SYS interface, persistent writes, FAT32,
physical FPGA protection or a new physical release. The prior exact
app proof, BASIC isolation and lookup-recheck profiles remain
reproducible, not silently replaced. The trusted functional host uses
a separately explicit one-use native-publication opt-in;
application proof alone never requests a native reader lease.

| artifact | SHA-256 |
|---|---|
| predecessor b2a HTML | `abbf1bb02c17689e701842786b946a31dd5fc466613cc7ea4ddc2cc8600f4135` |
| native linked IR2 instruction store | `04faf6f5f847426dd36f07a4f3f72a4b9db03a5cc916d7db2b990645d3a2da32` |
| candidate HTML | `865f0508e7bea562e077e4353b8512769ea510f8eb2d64e6fc8ff93814f9e2cb` |

Common 24,573/24,576 words (3 free), page1 7,270, page3 7,846,
page4 1,881, 52 checked linker gates. Remaining pages 5–7 are
reserved; move cold code before adding more common service logic.
This isolated ROM is **not** the integrated GFX candidate.

## State and memory ownership

Existing validated state4 is inert. New RAM3527 = authorized owner,
3528 = bounded request owner and 3529 = authorized committed mode.
These words were unused in the predecessor's private gap between
3521..3526 gate control and 3530.. file request. They belong to the
same 3200..3839 exclusive BASIC area; phase acquisition rejects
any nonzero new field before taking ownership and existing terminal
sweep clears them. No new MMIO allocation. Native readers still
require STATE2, MOUNTED1, marker1 and exact lease/count/header;
additionally, every query and file-ready check requires the live
authorized owner and committed mode. Existing ACTIVE/HIGH, owner
stamping, ticket and pending-HAL checks are retained.

```mermaid
flowchart TD
 A["Explicit app publication + verified payload"] --> B["Real first render state14, marker6 request"]
 B --> C["Native event11: exact owner and bounds"]
 C --> D["Protected bank218: all records, CRC, restore"]
 D --> E["Owner, mode, count, mounted, marker1"]
 E --> F["READY2 stored last; host read/store proof"]
 F --> G["Private owner-bound QUERY/FILE"]
 G --> H["Exit or mode change revokes lease"]
```

1. `armNextNativeOwnerPublication(checkedMountReceipt,name,mode)`
   explicitly opts into the earlier one-use app payload proof and
   subsequent distinct native request. Wrong filename/mode, copied
   receipt, TYPE/BASIC, unrelated command, loader failure or
   exhausted owner cannot request publication. Ordinary app-only
   opt-in continues to return only its host payload receipt.
2. At the actual state14 store continuation, after the actual ATX3
   validation/copy/owner/render witnesses and timer return, the
   trusted host independently checks the exact earlier receipt,
   live owner and metadata. It consumes that receipt and retains
   private pending evidence, writes only the designated four live
   lease words, REQUEST_OWNER and marker6 **last**. Normal unarmed
   native render executes a six-instruction cold-boundary check.
3. Native event11 runs the existing checked selector gate, page3 to
   page4 and back to the original page. Cold preconditions require
   state4, live request owner=ACTIVE=HIGH nonzero, correct requested
   and committed mode, app-valid/launch-consumed, no pending HAL or
   file handles/ticket/bank/phase, idle storage, real successful file
   status12 and bounded byte count, nonzero matching saved lease,
   exact header/count (1..256). Before and after the full protected
   CRC reread these are checked; every read is in bank218 under
   write protection. No record writes occur. Page4 commit writes
   AUTH_OWNER, AUTH_MODE, native count, consumes REQUEST_OWNER,
   MOUNTED1 and marker1, then STATE2 last. Event11 shares the
   existing restored KEY_POLL continuation with event9; host pending
   transaction identity is distinct, no return-address shortcut.
4. Host checks each actual decoded reread and each of the seven
   status/owner/lease writes, selector and whole independent record
   bank/header/cache, then issues a distinct frozen owner receipt.
   Consumed app and previous checked lookup receipts are no longer
   valid. A raw marker6 or marker1 at publication/private entry
   without authorized host context is withdrawn. CRC-valid changed
   bank records, forged return or partial commit can leave an inert
   native state value; the host withdraws marker/lease before the
   next private entry. Native readiness and live owner/mode checks
   reject it and revoke state on actual query. This is a trusted
   functional host contract, not cryptographic or physical protection
   against arbitrary raw memory corruption.
5. Host grant remains for the same actual owner and mode through
   ordinary non-idle render phases, but the receipt is not exposed
   while busy/pending; native private calls remain restricted to
   actual state14. Check independent metadata before private gate
   entry and actual decoded bank218 record reads during QUERY/FILE.
   Exit/failure/new owner, MOUNT, media/reset/retire, BASIC phase
   or mode-switch attempt irrevocably invalidate the lease. Native
   teardown clears grant fields and handles, preserving inert state4
   when no native grant/request exists. A native pending-file trap
   preserves F.STATE and queued HAL request while revoking authority.
   Old event1 uses META_CORRUPT on header entry, so clearing grant
   markers 1/6 must not clear a newly armed stage marker2.

The fixture's private gate calls supply controlled request fields and
entry PC **only in tests**, after an actual shell app launch and
native grant. QUERY stamps the actual owner rather than its raw
argument; STEP returns verified name/extent and one-use ticket;
FILE OPEN consumes this ticket, reads through native HAL, validates
size/checksum/padding and protected bank219 readback; FETCH returns
bounded words and CLOSE revokes the file handle. No public SYS or
app-controlled raw pointers. Exact native FILE payload integrity is
currently the existing checksum/padding/readback plus immutable
trusted media provider. A future public API must independently bind
actual private file payload to exact expected immutable bytes, not
claim cryptographic content authentication based on sum16 alone.

## Acceptance and measured cost

Four paired actual shell launches with real explicit native owner
publication (Counter TEXT/GUI, Writer GUI, and explicit actual IRQ
while native gate reads page4). Exactly 1,344 extra protected reads
for 84 records per grant; additional guest instructions 1,146,459–
1,146,528 (cold, one-time). Identical visible final text, underlying
media sector counts and staging writes. Ordinary app-only path with
keyboard event and two mode switches adds only 14 total guest
instructions in the measured workload. The earlier BASIC and recheck
functional paths and host-only app proofs remain isolated, exact
results; cycle changes separately ledgered. No claim about physical
cycles or device throughput.

Actual private fixture on genuine owner: find LETTER.TXT at record
50, query stamps owner1, exact 36 bytes/18 words fetched, wrong
handle and EOF denied, file close then owner close revokes, pending
HAL retained on forbidden owner close. Check same-mode event retains
one grant, toggle never restores it, fresh owner2 cannot reuse old
owner1 lookup token, BASIC after close and raw marker1/6/request at
BASIC entry fail closed without sanitizing index words. Independent
whole protected-bank comparison before private gate and actual
mid-query/mid-file decoded record-read witness rejects CRC-valid
changed metadata; payload checksum mismatch denies private file.
37 further host/native fault and lifecycle scenarios. Six host
semantic mutants rejected.

Native synchronous CPU/8-page instruction overlay/bank adapter/window
fixture uses independently generated checked metadata and completed
owner context; the actual shell/loader provenance is independently
exercised in functional JS above. Actual event11 and private query
or owner revoke path: 23 cases, six positive, 4,300,292 checks,
3,971,423 retirements, 4,624 protected reads (including query), three
actual IRQs, 40 cold selector requests; maximum 256 records, empty
request denied, owner65535 valid without wrap, six RTL machine-code
mutants rejected.

## Reproduction

Use SDK32, exact FreeSans and Icarus12. Define SDK, FONT, IV, D.

```sh
python Tools/package_atlas_dos_app_proof_candidate.py "$SDK" "$FONT" "$D/app"
python Tools/package_atlas_dos_owner_publish_candidate.py "$SDK" "$FONT" "$D/owner"
PYTHONPATH=Software/tools python Tools/test_atlas_mount_metadata.py "$D/app/APPS32.IMG" "$D/app/ALT.IMG" "$D/vectors"
PYTHONPATH=Software/tools python Tools/test_atlas_native_app_proof_vectors.py "$D/app/APPS32.IMG" "$D/vectors"
python Tools/test_atlas_native_stage_vectors.py "$D/vectors"
node Software/simulator/test_dos1f4_owner_publish.cjs "$D/app/candidate.html" "$D/owner/candidate.html" "$D/vectors"
python Tools/test_atlas_dos_owner_publish_mutations.py "$D/app/candidate.html" "$D/owner/candidate.html" "$D/vectors"
PYTHONPATH=Software/tools python Tools/test_atlas_dos_owner_publish_rtl.py "$FONT" --iverilog-root "$IV"
PYTHONPATH=Software/tools python Tools/test_atlas_dos_owner_publish_rtl.py "$FONT" --iverilog-root "$IV" --mutations
```

[Exact machine-readable ledger](atlas_dos1f4_owner_publish_cycles_v1.json).
Next: common ROM margin by moving genuinely cold routines to an unused
page with correct selector restoration, then exact private FILE payload
binding and stable error contract before public system calls. Integrate
GFX repair separately; hardware timing, DOM/physical M10 and final
filesystem persistence remain outside this acceptance.

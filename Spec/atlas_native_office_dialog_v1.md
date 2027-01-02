# OfficeDialog1 — four-row native file chooser experiment

The guarded OfficeSelection1 broker now supplies a canonical bounded
catalog page for a native chooser. The host re-observes the exact AOI1
notice, rechecks the guarded immutable catalog/receipt and re-observes
the notice again before exposing a page. Stale mount/generation or
authority loss permanently closes that selection. No document payload
is returned. Four names per page; 256 total names, aligned first index
0,4,...,252; an empty catalog has first index zero and zero entries.

## Private read-only page format

Exactly 104 little-endian 16-bit words (208 bytes), no physical mapping.
0=0x5044, 1=version 1, 2–3=notice serial, 4=owner, 5=profile,
6=mode, 7=active bank, 8=save flag, 9=key sequence, 10=total names,
11=first index, 12=row count, 13–16=receipt generation,
17–32=32-byte receipt SHA-256, 33–34=sector count, 35=16-bit additive
check word (entire page sums to zero). 36–103=four 17-word canonical
name slots: 1–16 uppercase ASCII letters/digits or interior ._-,
NUL/zero padding, profile-specific .ASH or .ADB suffix, unused rows zero.
The additive check is a corruption check, not cryptographic identity
or authorization; the protected source and exact receipt are still
independently required. The HPS verifies the full image on each
page request; latency on real removable media is unmeasured.

## Native experiment

Separate exact ROM SHA-256:
`5d9c06950d2925f4e0c60cf64686fc40ec0476f1d55893aa08455a0d1a2dea3d`.
Common and pages 1–7 bit-identical to OfficeIntent1; prior initialized
page0 instructions remain identical except the trailing unreachable
guard. Common 24,546/24,576, page0 **8,191/8,192**. Do not expand
page0 without reclaiming space or a deliberate new linker layout.
Existing AOI1/AOW3/SAVE code pins remain unchanged and must refuse this
new image until separately requalified.

The cold native fixture has an independently staged modal page at
RAM3616–3719 and independent expected serial/first/profile 3720–3723;
status/scratch 3724–3731. This overlaps old exclusive DOS control/
capture staging and is **not a general allocation**. Fixture must
own gate16/event32 while actual app owns the foreground, no file/
DOS/HAL authority or other modal/transfer, selector0, Hack+ GUI,
owner/highwater/mode/bank and frame context exact. Actual physical
protected transfer and safe admission are still future work.

The assembled guest validator checks fixed shape, owner/input context,
count/page/rows, canonical names/suffix/padding, all 104 words and
expected serial. The native render calls existing ROM fill/glyph/font/
presentation services directly, on the inactive surface only. The
four-row OPEN/SAVE view uses 854×480 logical pixels; keyboard Up/Down,
Enter and Esc sample from modal-local scratch, independently of the
ordinary key sequence. Held opening, navigation and decision keys
cannot repeat or leak. Enter on an empty list is ignored. Current
SAVE title is only a row-proposal/cancel experiment, **not** an
overwrite/new-file UI. No mouse or native page switching yet.

The two actual retired decision markers are ADP_GUI_CHOICE (selected
row in 3726) and ADP_GUI_CANCEL. This is a proposal, not a native
file operation or a grant. The original app's state/frame banks stay
untouched. On close wait for key release, recheck owner and phase,
scrub page and scratch with word readback, clear gate and schedule
the existing native app redraw. Any owner/phase loss during visible
or closing modal traps/quarantines instead of resuming the app.
A malformed page is refused before drawing. No TEXT fallback.

![Exact native functional RGB332 raster at 854×480](../Doc/figures/atlas-office-dialog-candidate.png)

## Observed verification

- 196 guarded page cases, 151 independent canonical byte-vector matches.
  97 guarded regular-image pages identical in independent Python,
  x86 and Cortex-A9 QEMU (portable directory-FD fixture guard). The
  real Linux mount-id witness passed x86 cases, but cannot establish
  its mount identity under QEMU user-mode; no target mount test claimed.
- Assembled independent page validator: 1,823 cases (all 1,664
  single-bit mutations, repaired checksum malformed fields/names,
  boundary and authority drift), 2,297,217 retirements, maximum
  3,204, 354 ROM words. Actual synchronous protected overlay
  90,112-word load/readback and native validator 36 cases, 702,465
  checks, 70,460 retirements, 411,373 modeled clocks.
- Actual complete-ROM functional native video/input path and real
  disposable guarded C catalog page; independent RGB332 raster
  oracle. All three GUI profiles OPEN navigate/select and restore,
  empty OPEN ignores Enter, SAVE cancellation, malformed page,
  unowned entry, owner loss during visible and closing phases.
  Held keys, exact original frame pixels, bank state, disk request
  log and no TEXT fallback checked. Initial four-row sheet render
  283,040 guest retirements; DB1/DB2 288,515; SAVE 294,062.
  Empty list 94,495. Closing path 1,483 retirements before the
  ordinary app redraw (not a measurement of full redraw time).
  Full redraw on navigation is an explicit candidate cost.

No native dialog HPS transport, independent action witness, trusted
selection/admission or real OPEN/SAVE dispatch follows yet. No
hardware/target fit, actual keyboard, HDMI or physical file access
claimed. Next: independently observe exact retired choice/abort
and bind a protected paged transfer and user selection, then actual
grant. Do not promote this profile as a new physical RC.

## Independent choice observation and guarded proposal binding

The same exact OfficeDialog1 ROM now has a separate source-only
CPU-clock retired witness. It requires externally proven code identity,
page ticket, original notice, owner/profile/mode/bank/action, admitted
page interval, live modal gate and actual presentation proof. Entry
spends a monotonic notice serial. It checks exact validator start/success
writes, initial row, successful present, actual KBD sample at the
specific modal read PC, release/press, and exact selected-row writes
at Up/Down PCs. The validator's earlier use of the same RAM counter
is distinguished from an actual selection. Table mutation, context,
page/ROM/gate loss, invalid transition, stale/held key and unproved
presentation cannot mint a choice. An IRQ interrupts a partial input
proof; full IRQ integration remains separate. After an independently
observed decision, a read-only proposal contains the exact serial,
ticket, owner/profile/mode/bank/action and absolute row index (511 for
cancel). Acknowledgment consumes this proposal only. Context loss before
or after decision masks it, including during modal close. Serial
high-water survives local CPU reset/ROM trust dip until coordinated
reset. No physical window or grant is defined.

The C choice binder issues a verified page with an independently
assigned monotonic nonzero ticket, retaining exact bytes privately.
A trusted independent observer must return two identical results
for the exact page notice/ticket/context and a row within the issued
page. The selected canonical name comes only from the held page,
never guest text or an address. The existing choice broker checks
live notice and immutable current receipt/catalog again before
releasing a one-shot OPEN plan. Cancel releases the view. A known
absent decision remains pending; torn/ambiguous/mismatched results
fail closed. Existing-file SAVE with ordinary Enter is explicitly
refused (FWR_EXISTS); it is not overwrite confirmation. New-name and
overwrite UI still needed. No operation or write follows a plan.

Verification: 35 positive/negative unit scope checks; seven actual
linked functional ROM retirement traces, 4,949 scope-visible events,
4,033 witness checks, five decisions of which one is revoked during
close; malformed/owner-loss cases yield no result. Four surviving
RTL results replayed through the C binder and real disposable AtlasFS
catalog with exact same 208-byte page SHA-256 as the visual ROM test.
64 C binder checks cover pending/malformed/torn/context/serial/ticket,
paged row bounds, repeated proposal, cancel and explicit denial of
ordinary SAVE overwrite, unchanged disk. Source cross-compiled for
Cortex-A9, no target execution claimed. Retirement trace replay is
not a full CPU+display RTL test. Independent staged-page/notice/
presentation callbacks are still integration fixtures. Next protected
coherent HPS page staging/result observation and exact grant binding;
no physical address or code pin replacement follows from this result.

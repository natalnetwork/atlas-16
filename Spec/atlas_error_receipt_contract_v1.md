# ERR2a — scoped evidence of actual native diagnostics

This separate functional-runtime candidate retains the exact ERR1
four-page ROM and SDK32 media, not a new SDK or a native diagnostic
syscall. The previous catalogue and short native BASIC messages remain
unchanged. A trusted emulator host may obtain a fresh, read-only
diagnostic receipt; it cannot use a receipt to authorize I/O, a device
retry, recovery, or a hardware operation. Native protected storage and
the physical supervisor are subsequent gates.

## Why a status word is not sufficient

RAM188 is a shared numerical shell outcome; RAM9990..9993 are the BASIC
status, result, output count and source line. A previous command may have
left the very same status as the current command. Merely finding 74 in
RAM188 and 8 in RAM9990 does not prove a new divide-by-zero. Equally,
the shell increments its response counter at SHELL_OUTPUT_DONE before
the last console frame commit is drained. Both facts are verified in the
actual linked ROM.

The [packer](../Tools/package_atlas_error_receipt_candidate.py) accepts
only the exact ERR1 host HTML SHA256
`5e74a9083dea57c5dc1bc80ef73c078dd2ee29003b9be7b745e1399ef95f9179`,
label SHA256 `46ab5bf0dbaf94d2ce72c6787f612d673562958a87120c3aae4108a13e640cd3`
and ROM SHA256
`84a26a5f3e74311fe486938018dc7a90de147d9802b945a9b9b7906a2ec02ad3`.
It re-enumerates all 72 mapped status writes, checks the exact BASIC
commit writers at page 1 PCs 24829, 24833, 24837 and 24841, the
response-counter instruction and three terminal self-loops. The actual
ROM and disk bytes are identical before and after the patch.

```mermaid
flowchart TD
 A["Actual shell Enter dispatch"] --> B["Revoke previous receipt"]
 B --> C["Observe exact status writer"]
 C --> D["Native response counter + idle"]
 D --> E["Wait for pending screen / I/O"]
 E --> F["Fresh typed receipt"]
 B --> G["Native guard stop / quarantine"]
 G --> H["Distinct terminal receipt"]
```

## Receipt contract

The [observer](../Software/simulator/atlas_error_receipt.js) is wrapped
around the actual pinned functional CPU class. It uses private per-object
state rather than a guest-supplied generation or status. Its only public
diagnostic operations are currentDiagnosticReceipt(),
isDiagnosticReceiptCurrent(receipt), and retireDiagnosticSession() for
the trusted host's lifecycle. Receipt identity is an immutable object
reference; a cloned or previous receipt is not current. No result or
plain text supplied by an app becomes diagnostic text.

At actual common SHELL_DISPATCH with a native Enter sample and shell
input phase, the previous receipt is invalidated. A normal response
requires a single exact mapped writer (page, PC, raw value), actual
SHELL_OUTPUT_DONE, the matching increment of the 16-bit response
counter and a subsequent actual KEY_POLL in drained shell input state.
A counter wrap is not a new identity by itself. A wrong or missing
writer with an independently established response completion gives
SYS-000; an uncertain counter/completion gives no receipt. During the
real app begin/restore, prior status evidence is revoked; the app's
own active events are not standalone shell responses. A completed
native app close can issue its own final shell diagnostic.

A BASIC refinement requires all four exact native writes in order
after SB_EXEC_RETURN, no duplicates, and the same bounded tuple at
status publication and at final completion. The temporary values are
checked while the guest retires. A changed, dropped or replayed detail
write cannot borrow a previous BASIC failure. If the shell itself
genuinely reported 74 but detailed proof fails, SH-074 is retained with
uncertain specific cause and no source line. An unproved success detail
cannot become a successful result. During an actual INPUT wait no
receipt is current; cancellation is a distinct BAS-011 result.

The returned object contains only code, kind, certainty, catalogue
problem/recovery/data state, terminal type, bounded domain/raw/page/PC
and optional validated line. It contains no file name, command, result,
raw memory, input contents or unbounded trace. On reset, load attempt,
media-replacement attempt, actual app lifecycle or explicit host
retirement the previous identity is invalidated. The browser's actual
reset retires even an old CPU object still held by a caller. The
current bounded fields are checked on each observed retirement and
when the receipt is requested; restoring a changed value after an
observed retirement cannot resurrect it. Arbitrary hostile mutation
of the JS host between observations is outside this trust boundary.
There is no physical memory, guest-accessible receipt object or public
ROM interface in this candidate.

## Non-return paths

Separate [terminal codes](atlas_error_terminal_catalog_v1.json) describe
native guarded stop conditions without fabricating a response-counter
increment or completed operation:

| Code | Verified boundary | Recovery limit |
|---|---|---|
| SYS-001 | FAIL then IDLE self-loop, boot failure marker | Check self-test, controlled reset |
| SYS-002 | SHELL_APP_QUARANTINE then KEY_POLL, state 15 | Do not start another app; preserve evidence |
| SYS-003 | DOS1D_FATAL then DOS1D_TRAP self-loop | Do not retry; check pending I/O |
| SYS-004 | DOS_OWNER_TRAP then DOS_OWNER_STOP self-loop | Verify owner and outstanding I/O |

An actual retired jump into the correct terminal loop is required.
A fabricated state 15 with no native entry cannot produce a
quarantine receipt. All four report uncertain underlying cause, no
verified successful operation, no claimed safe retry or durability.
A generic host exception invalidates evidence and is not converted
into a made-up native failure. Additional hardware/device/GUI error
domains still need their own qualified original producer boundaries.

## Abnahme und Zyklusbudget

[Regression ledger](atlas_error_receipt_cycles_v1.json): 37 paired
actual shell responses, 31,583,286 functional guest instructions on
each side with identical output hashes, raw outcomes and response
counts. Full paired real GUI launch/key/close and BASIC
pending/cancel sequences also match exactly. The ROM word count,
common/bank allocation and all guest instruction sequences are
unchanged. There is deliberately no assertion of zero JavaScript
observer overhead, and no FPGA clock measurement.

23 lifetime/terminal scenarios include direct native device-read
fault during bootstrap, actual owner and DOS gate guard fail-stop,
real failed application selector restoration and quarantine, normal
GUI close, actual BASIC INPUT cancellation, duplicate/wrong/missing
status and detail stores, transient detail/status changes, counter wrap,
changed count, frame-drain delay, reset, media replacement, retirement,
and forged quarantine state. Six exact profile/label mutations and
eight compiling host semantic mutants are rejected; real offline
Chromium tests actual BASIC diagnostics, GUI lifecycle and retirement
of an old CPU after reset and media selection, with no external
requests or page errors. ERR1's original 37 captured shell events,
five catalogue tests and 15 paired BASIC formatting cases reproduce
their pinned ledgers, including existing second-guest Editor rendering.

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk
python Tools/package_atlas_gui_reuse_candidate.py SDK32.zip FreeSans.ttf /tmp/err1 --dos-cleanup --basic-errors
python Tools/package_atlas_error_receipt_candidate.py SDK32.zip FreeSans.ttf /tmp/err2a
python Tools/test_atlas_error_receipt_profile.py /tmp/err1 /tmp/err2a
node Software/simulator/test_err2_receipts.cjs /tmp/err1/candidate.html /tmp/err2a/candidate.html /tmp/err1/labels.json /tmp/err1/APPS32.IMG
python Tools/test_atlas_error_receipt_mutations.py /tmp/err1 /tmp/err2a
python Software/simulator/test_err2_receipts_browser.py /tmp/err2a/candidate.html /tmp/err1/APPS32.IMG --chromium /path/to/chromium
```

The next ERR2b can use this exact lifecycle evidence as a reference
for a native compact diagnostic record in a separately qualified
ROM/RAM allocation. Integrate with immutable-media DOS development
without changing current SDK32, build new exact RTL and functional
budgets, and distinguish native guest authority from observation.

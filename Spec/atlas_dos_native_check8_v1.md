# ROMBANK9h — explicit eight-bank AtlasOS cold preflight

This is a distinct source-only IR2/functional-runtime/native RTL candidate
derived from the exact DOS1f4a AtlasOS/SDK32 profile. It does not update
the production SDK, grant native file reads, or program a board.

## Why place the preflight in bank 4?

The DOS1f4a four-bank image has only 167 usable words remaining in
bank 3. The preflight is cold: it performs a full second protected
verification only after an explicitly armed, genuine MOUNT. Moving it
is preferable to slowing the hot bytecode, shell or file paths. The
private query/capture machinery and original common return retain their
existing addresses. Page 4 gets its own same-page CRC copy because the
CRC routine returns through a saved PC, not an arbitrary banked address.
Moving only the code without that local return would not be correct.

```mermaid
flowchart TD
 A["Common: checked event9"] --> B["Bank 3: dispatcher"]
 B --> G1["Common gate: select4/readback"]
 G1 --> C["Bank 4: preflight + local CRC"]
 C --> G2["Common gate: select3/readback"]
 G2 --> D["Bank 3: original return"]
 D --> E["Common: validated saved selector"]
```

Cold success and failures return to bank 3 through checked common
far gates. The original common return still checks event/busy and
restores the saved original selector; no dynamic far return is added.
Failures branch to the existing bank3 error/restore paths (including
protected data-bank selector restoration) rather than inventing a
second independent DOS error-handling implementation. The five added
gates fit in common ROM; ordinary paths only see relocated exact gate
operands, not an extra jump or live return instruction. Page4 entry
is reached only through the actual event9 path. The current native
gate validates state, epoch/metadata/count and checks all 16 words
per record under the protected data bank as before. Marker4/state4
remain **checked, not ready**. No public SYS/file API or new permission.

## Profile and image contract

`build(source, profile=4)` remains the default with the prior SHA
`12a5a8a7abf1ebc3211256ecd8cd349a77cb3a0a007b866f5e5a97957ce6aab1`.
The partitioner rejects four extra pages without the explicit 8 profile
and rejects implicit profile negotiation from size or manifest. IR2
requires four explicit source pages beyond the prior banks. Bank5–7
currently contain deliberate FAIL entry stubs and no gates target them;
they are not usable operating-system space until a later linked service
is reviewed. In the derived functional adapter only, the explicitly
selected eight-bank geometry requires exactly 90,112 words and refuses
selector operations for the reserved banks; the original default
four-bank runtime source and exact HTML are unchanged. The actual
hardware instruction-store can publish up to eight pages; the offline
source and gate audit, not a physical privilege mechanism, ensure
the reserved entries are not selectable through this candidate's
trusted native service code.

IR2 image SHA256
`a32518870394d7cd08211d8c13692f9f2829fcf13bf8e784166fbd82d94c1192`
(180,224 bytes); derived HTML SHA256
`700220fd28e684ae17f24e04e94e5756dcf9c56df53bd84214a42604b89aa197`.
Prior host hook and old common/bank labels retain their checked
locations. The host now witnesses the exact effective reads and
actual native marker/state store sites in bank4, not merely a
plausible returned status. Fault tests still reject forced return,
CRC failure, CRC-valid retained metadata mutation, stale or copied
provider receipts, reset, remount, and lookup revocation.

| Region | IR1 words | IR2 words |
|---|---:|---:|
| Common | 24,271 | 24,351 |
| Bank0 | 5,591 | 5,591 |
| Bank1 | 6,621 | 6,621 |
| Bank2 | 3,523 | 3,523 |
| Bank3 | 8,025 | 7,530 |
| Bank4 | — | 597 |
| Banks5–7, each | — | 4 |

There are now 662 words spare in bank3 (+495), 7,595 in bank4 and
225 in common. The eight-bank store has 90,112 words/176 KiB.
This is assembly/linker accounting, **not** a Cyclone V fit report.

## Verified instruction budget and native tests

Four actual paired images (0/5/84/256 records), 345 records,
5,520 stage writes and readbacks plus 5,520 protected check reads;
identical output text, disk sectors, metadata and CRC. Exact two cold
crossings 3→4→3 for the successful check; also confirmed failure
unwind 4→3 with no checked state. Each successful native cold
preflight adds exactly 34 functional guest retirements (two 16-word
gates plus the two-word return stub), independent of record count.
Aligned unarmed boot/MOUNT/LOOKUP and ordinary stage-only MOUNT/LOOKUP
are **exactly equal** to DOS1f4a; a later ordinary lookup after the
checked MOUNT also costs exactly the same. Prior stage-only +6
response cost from DOS1f4a is unchanged, not an additional +6.
Real functional Writer and BASIC non-opt-in workloads are exactly
42,810,966 and 25,934,745 guest retirements respectively in both
profiles, with the original functional assertions and bank counters.

Actual eight-page synchronous instruction store/CPU/bank-adapter
RTL test loaded and read back all 90,112 physical words in its
isolated fixture; 12 parser cases, 16 check gates, 544 protected check
reads, 2,946,901 retires, 6,117,612 checks, 2,256 stage writes and
2,793 total reads, 18 actual IRQs (6 in bank4), 468,942 bank4 retires,
29 cold selector requests including the failed missing-bank4 attempt.
Both missing fifth/fourth banks fail closed; no check/reader grant.
The extra missing-bank test performs a genuine additional stage
on a four-published-page store; its 48 writes and 48 readbacks are
included in the RTL total. Every retired native instruction is
compared with the exact selected image. Actual private live-owner
query from checked4/marker4 still fails without bank access.
Previous four-bank DOS1f4a and stage-only DOS1f3 RTL ledgers remain
exact (2,893,401/1,297,113 retirements, 5,748,563/2,652,509 checks).
The full old stage-vs-check functional and fault suite passed for
the old image and the isolated wide candidate. Two semantic mutants
(native page4 CRC skip and host retained check skip) were rejected.
Actual offline Chromium verified real MOUNT/check, ordinary lookup,
unarmed remount and prior CPU retirement on reset. No network traffic
or page errors. None of these are measurements of host wall time,
FPGA cycles or physical ROM performance.

[Exact paired functional and synchronous RTL ledger](atlas_dos_native_check8_cycles_v1.json).

## Reproduce

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk
python Tools/test_atlas_dos_native_check8.py FreeSans.ttf
python Tools/package_atlas_dos_native_stage_candidate.py SDK32.zip FreeSans.ttf /tmp/stage
python Tools/package_atlas_dos_native_check_candidate.py SDK32.zip FreeSans.ttf /tmp/base
python Tools/package_atlas_dos_native_check8_candidate.py SDK32.zip FreeSans.ttf /tmp/wide
python Tools/test_atlas_mount_metadata.py /tmp/base/APPS32.IMG /tmp/base/ALT.IMG /tmp/vectors
python Tools/test_atlas_native_stage_vectors.py /tmp/vectors
node Software/simulator/test_dos1f4_native_check8.cjs /tmp/base/candidate.html /tmp/wide/candidate.html /tmp/vectors
node Software/simulator/test_dos1f4_native_check.cjs /tmp/stage/candidate.html /tmp/base/candidate.html /tmp/vectors
node Software/simulator/test_dos1f4_native_check.cjs /tmp/stage/candidate.html /tmp/wide/candidate.html /tmp/vectors /tmp/wide-fault-ledger.json
python Tools/test_atlas_dos_native_check_rtl.py FreeSans.ttf --iverilog-root /path/to/iverilog/usr --profile 8
python Tools/test_atlas_dos_native_check_rtl.py FreeSans.ttf --iverilog-root /path/to/iverilog/usr
python Tools/test_atlas_dos_native_stage_rtl.py FreeSans.ttf --iverilog-root /path/to/iverilog/usr
python Tools/test_atlas_dos_native_check_mutations.py /tmp/stage/candidate.html /tmp/wide/candidate.html /tmp/vectors
python Tools/test_atlas_dos_native_check_regressions.py /tmp/base/candidate.html /tmp/wide/candidate.html /tmp/base/APPS32.IMG --profile 8
python Software/simulator/test_dos1f4_native_check_browser.py /tmp/wide/candidate.html /tmp/vectors --chromium /path/to/chromium --profile 8
```

The next DOS work still needs a distinct current-provider publication
transition and actual owner lifecycle. The legacy loader performs
LOOKUP before app owner issuance and LOOKUP currently revokes staging;
do not infer live app permission from the relocated preflight. A
subsequent checked publication must safely re-establish proof across
that lifecycle, validate private QUERY/FILE first and only then expose
controlled public calls. Physical HPS/Qsys, CDC edge constraints,
actual fit/timing, FAT32 and persistent write remain unqualified.

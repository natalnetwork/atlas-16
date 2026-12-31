# DOS2bq: service-owned ADW1 and three-port journal gate

Status: opt-in source-only candidate. Actual AFSB, AFGE and ADW1
windows/CDC and C regular-image store tested together; native scope,
boot generation and trusted board authority in this test are explicit
fixtures. Not an R8 mapping, physical driver, FAT32 or user SAVE release.

## Why an extra AFSB feature is necessary

The previous packed-frame host window deliberately rejects new commands
between a completed CLAIM and PUBLISH; the actual ADW1 provider needs
a fresh, coherent independently observed AFSB CLAIMED state immediately
before and after its ADW1 query. Reusing the earlier CLAIM result twice
would be insufficient. The source-only `WITNESS_SNAP=1` parameter
allows a read-only SNAP only in H_RSP_WRITE after all 141 packed words
have been consumed, before the first response word, while the actual
capture remains valid. Boot, lease, owner, ID and staged word must all
be zero for the query. SNAP never consumes payload, changes frame
identity or starts a backend operation. Word 30 returns WNS1
(`0x31534e57`) only in this opt-in profile. The default profile and
existing R8 package are unchanged; the service refuses to admit an
owner when the feature proof is absent.

## Ownership and ordering

The trusted serialized managed service owns one ADW1 client, not an
externally supplied native observation. The exact Writer digest comes
from the actual pinned client. The service creates the client before
publishing the first immutable owner proposal, on the pinned fresh
reset generation. It rebinds before later owner proposals, only after
independent withdrawal/drain; canceled and rejected owner proposals
consume their leases. The client's query nonce never resets between
leases in one coordinated reset generation. The actual AFSB transport
takes every snapshot; raw independent board authority is required for
both AFSB and AFGE and absence of a live grant is proven before rebind.
No new session can resurrect a poisoned client.

The supervisor's immutable optional finish gate is called **after**
AFSB revoke plus independent SNAP/readback but **before** durable
journal release or recovery reconciliation. Managed ADW1 service
stops/drains AFGE first even when no document job is pending. Every
path (including underlying grant failure/fence) that might clear
the journal therefore uses the same gate. Two stable ordered samples
confirm AFSB/AFGE capabilities, WNS1, quiet and accessible STOP
status, ADW1 capability, inactive/no pending ADW1 status, both actual
ADW1 clock-domain drain outputs and independent withdrawal. Neither
ACK nor cached finish is drain proof. A change of reset generation
or reasserted fresh-reset state after nonfresh proof permanently
fences this service. A latched ADW1 fault is not a pending transaction
if the actual two independent drain signals and inactive status prove
quiescence; a poisoned ADW1 client still cannot be rebound.

No journal is cleared after ambiguous drain. A later exact independent
drain may permit read-only recovery of the original outcome and exact
acknowledgment, never replay a storage write. Live physical owner/
mapping/reset providers must serialize and hold withdrawal across
the final durable release: samples alone cannot prove absence of
a race with an external actor. No real device is accessed.

## Reproduction

```sh
python Tools/test_atlas_file_hps_witness_snap.py --iverilog-root /path/to/iverilog
python Tools/test_atlas_file_hps_adw1_service.py --iverilog-root /path/to/iverilog
python Tools/test_atlas_file_hps_adw1_mutations.py --iverilog-root /path/to/iverilog
```

Actual source-only test: 21 WNS1 clock/phase/default cases (3 ratios),
18 managed service lifecycle cases, 16 coherent GO/ACKs across two
leases (two committed exact document versions), 11 compiling mutants.
Next: bind all three windows to a single actual linked CPU/retirement
fixture, then privilege-qualified physical map and fresh board
synthesis, TimeQuest, CDC, and board acceptance. The qualified R8
timing report did not include ADW1 or WNS1.

## DOS2br: linked CPU and authenticated composition

The exact Writer candidate now runs on the synchronous CPU, real
bank bridge/window, actual retired native witness, authenticated
AFSB+AFGE composition and ADW1 window simultaneously with the
managed C service. WNS1 reaches the composition via opt-in parameters.
Exact ADC1/ADR1 bytes and terminal document contents checked. The
HPS association/boot/owner proof is still an explicit fixture, not a
production cross-domain map.

In the authenticated composition, stopping AFGE independently
withdraws AFSB. A normal idle query issued **after** this withdrawal
can only see the fenced transport, even if the last guest response
was previously consumed. The managed service first obtains an exact
live IDLE/last-ID snapshot and freezes further trusted operations
(`atlas_sup_prepare_finish`), then stops AFGE, then revokes/drains
AFSB and checks all three physical-window witnesses. Preparation is
not itself drain proof. Failed preparation fences; a subsequent
new guest request cannot be serviced or reach persistence; a
fault clears the preparation. Pending journal recovery remains
read-only and requires the same final three-port gate.

Reproduction: `Tools/test_atlas_native_document_managed_live_rtl.py`
with `--font` and `--iverilog-root`; `Tools/test_atlas_file_supervisor_prepare_finish.py`
and `Tools/test_atlas_file_supervisor_prepare_mutations.py`.

## DOS2bs: actual HPS-clock coherent identity

The ADW1 host-side context is now produced directly by the AFSB
host-clock endpoint, ONLY after the host ACK of an exact returned
WNS1 SNAP. The CLAIMED response must match the captured frame and
all counts; an IDLE response must contain the actual prior nonzero
request ID, armed state and no payload. Fields come from the returned
CDC payload, not the staged input or unclocked CPU-side wires.
Before ACK, during a new staged command, PUBLISH/response transfer,
STOP, access loss or default-disabled profile the context is invalid
and every field reads zero. AFGE adds actual synchronized grant
activity, no pending/outstanding offer, exact offer ACK and no stop.
The ADW1 CPU-side witness still independently verifies the same
owner/lease/request, state and native scope. The C client still
requires both fresh AFSB snapshots around each query.

The actual linked CPU + three-port C test has no longer any fixture
copying CPU-side context into HPS. It asserts the actual HPS GO
context equals the currently observed native request. Boot/owner
authorization, code-protection and the independent coordinated reset
generation remain test fixtures.

The proposed relative ADW1 aperture is 0x40900, 128 bytes (32
32-bit words). This is only a collision-checked proposal. The
existing exact R8 generated .sopcinfo (pinned SHA-256 in the report)
has no overlapping block in all four HPS/bridge/ARM views; all
previous four apertures match. No ADW1 hardware map has been
created or accessed. See atlas_adw1_proposed_aperture_v1.json.
Next: dedicated source-only combined native component, integrate
exact documented code monitor and ROM identity into separate
board profile, independently qualify reset/drain/driver and
fresh Qsys generation/map/fit/CDC before programming.

## DOS2bt: reusable source component and distinct Qsys source

The actual three-window composition is encapsulated in
`atlas_native_doc_hps_service.sv`; actual retired submit/ACK
acceptance is passed by the authenticated guest frontend, and the
CPU-domain ADW1 drain has a separate HPS 2FF synchronizer (not a
raw CPU-clock level). The source component masks native owner live
when ROM trust, code protection, Hack+ mode or CPU reset are
unqualified. Real native CPU/save/fault tests use this exact source,
not an independent test-only wiring of the production blocks.
ROM trust, code protection and independent native owner are explicit
inputs; three separate denial cases show they must not be bypassed.
The existing board need not enable this component.

`Tools/prepare_file_document_qsys.py` derives a separate source-only
Qsys definition with the previously collision-checked 0x40900
128-byte relative conduit, reusing the existing 5-bit word-addressed
same-clock conduit IP. Actual prior modules, routes, exports, global
settings and shared resets checked; no board shell, project, compiled
bitstream or actual generated map. Next integration sequence:
[board plan](atlas_adw1_board_profile_plan_v1.md).

# ROMBANK9g — ATB2 over the existing independent-clock relative register path

Source-only simulation composition. The already reviewed
`atlas_overlay_register_cdc` has a profile-neutral 44-bit access envelope
and 32-bit response. It therefore does not require widened CDC data
fields for ATB2: the separate address/data and count registers still
fit the same outer relative bus. In this candidate, that CDC is wired
to the **distinct** ATB2 bridge in the Atlas device clock and to the
actual ATO2 eight-page native CPU slice.

```mermaid
flowchart LR
 H[Host clock<br/>relative bus] -->|44-bit request| C[CDC mailbox]
 C --> D[Device clock<br/>ATB2]
 D --> E[ATO2]
 E --> F[8-page store + Hack+]
 C -->|32-bit response| H
```

The previous ATB1 CDC, ATB2 same-clock bridge, ATO2 transport and
eight-page CPU RTL remain byte-identical. No implicit profile upgrade:
the host must read 0x41544232 from relative word 0 and 0x41544f32
from relative word 2. A mismatched underlying ATO profile cannot
submit or show a valid lease.

## Clock and request contract

The relative Avalon-like bus access is a single outstanding operation,
not a posted write. Its envelope has six word-address bits, two
read/write strobes, four byte-enables, and 32 write-data bits. A pure
read canonicalizes unused write data to zero; invalid byte enables
and dual read/write strobes are kept for the actual bridge to reject.
An access is launched only as one immutable payload. The control toggle
travels across a two-stage synchronizer; the data is held stable until
the target receives it, not passed through one synchronizer per bit.

An accepted target read samples its actual register data and returns
32 bits; a write returns zero. This confirms completion of one relative
bus access, not acceptance of an ATO2 operation or release of the CPU.
The host holds address/strobes/data until a matching completion edge.
A malformed change while waiting must not receive the previous reply.

The exact same effective device-domain lease is fed into ATB2 and
ATO2. A fresh coordinated reset clears the mailbox lifetime and
requires a new idle observation with host clock running and the
trusted lease request freshly low then high. A stopped clock during
reset cannot confer a fresh grant from stale armed state. The target
may not resume on a held old lease; a detected malformed host access
revokes the lease. Already accepted effects are not retroactively
undone. A valid RUN reply must still be read and explicitly ACKed
with its exact epoch/sequence. Lease withdrawal before that
destination-side ACK edge overrides even a matching ACK; no native
instruction may retire under the revoked run.

## Reproduce

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk
python Tools/test_atlas_overlay_register_cdc_v2.py --verilator /path/to/verilator
python Tools/test_atlas_overlay_register_cdc_v2.py --verilator /path/to/verilator --mutations-only
python Tools/test_atlas_overlay_register_cdc.py --verilator /path/to/verilator
```

The new standalone testbench uses the actual independently pinned
native eight-page image used for ROMBANK9f, 90,112 little-endian
16-bit words (176 KiB). It drives the exact relative register protocol
through the asynchronous access crossing, deliberately inserting one
device wait cycle per access. Across the completed full-image windows
an independent source/target monitor checks **all 44 payload bits**
and one-to-one counts at the real accepted edges. The actual loader
writes and reads every image word, independently checks SHA-256,
and reads both separate 17-bit counters at 65,535, 65,536 and 90,112.
A released CPU runs a real linked program switching banks 7 through 0,
checking both native signature masks and restored common scratch.
A separate full image is held through RUN response and revoked at the
actual crossed matching ACK. The native retirement count must not
advance in that case.

Tests include malformed/partial accesses, missing thirteenth staging
field, invalid reserved bits, ninth page/out-of-range address,
typed-profile mismatch, immutable request under valid/ready
backpressure, duplicate GO, stale strobe after reset, stopped host
clock, held old lease, changed in-flight host payload, wrong ACK
identity, and actual reset during a running image. This is a logical
simulation with two deliberately unrelated test-clock ratios,
not a measurement of FPGA/HPS delay or installed clock rate.

## Physical boundary

No absolute region, MMIO device, Qsys component, physical programming
file, constraint signoff, or generated eight-bank release is created.
The bundled-data crossing still requires endpoint-specific timing
and skew constraints, synchronizer identification, reset-ancestry and
pulse-width/recovery/removal review, validated Avalon waitrequest
behavior, trusted supervision including upstream drain/watchdog, and
a separate actual Quartus fit/TimeQuest/board acceptance. An
asynchronous simulation cannot quantify metastability or routing
margin. The native CPU slice here is the isolation fixture, not the
full guest OS or production Atlas16 top.

## Isolation of current board projects

The full/wide/native project generators were checked against their
committed QSF/SDC/QPF files before completion. They detected a
pre-existing source-inventory drift from adding the distinct ATB2
bridge: the unused module had been picked up by the old generic RTL
file enumeration. The default profile now explicitly excludes that
logical-only module alongside ATB1, CDC, ATO and SHA. The regenerated
full, wide and native project contents match the committed versions
byte for byte; the existing source-only ATB1 Qsys derivative/package
continues to reproduce its exact 38-file ZIP. No production project
or generated programming file is changed by this step.

## Exact verified logical budgets (Verilator 5.032)

| Quantity | H/D 7/11 ns halves | H/D 13/5 ns halves |
|---|---:|---:|
| Test checks | 38,728,371 | 38,638,241 |
| Completed typed replies | 360,461 | 360,461 |
| Host raw reads | 2,923,216 | 2,900,678 |
| Host raw writes | 6,127,905 | 6,127,905 |
| Target raw reads | 2,923,216 | 2,900,678 |
| Target raw writes | 6,127,905 | 6,127,906 |
| Exact audited 44-bit accesses, source/target each | 9,050,891 | 9,028,353 |
| Target stall cycles | 9,051,120 | 9,028,583 |
| Device cycles | 81,461,497 | 176,058,788 |
| First native run retires (host completion alignment included) | 506 | 515 |
| Native bank changes | 8 | 8 |
| Independent native masks | 255 / 255 | 255 / 255 |

The single extra target write in the 13/5 case is **not** an unexplained
duplication: it is the original abandoned relative staging write
accepted before the asynchronous changed-master fault reached the device.
The dedicated abort monitor verifies its exact original payload
(address 16, data 1, full byte enables, write only); the attempted
replacement data 2 never reaches the target. Staging is cleared on
lease loss, no typed GO is generated by that incomplete access,
and no replaced access is acknowledged. Both reset-aborted accesses
(stale pre-reset write and running-image read) never reach the target.
The final correspondence assertion accounts exactly for the one
abandoned original effect. This is why a protocol fault cannot be
interpreted as “no target-side effect”; the supervisor must reconcile
the actual held/unpublished state. Every audited full-image access has
one source capture and one matching target acceptance.

Both clock ratios independently completed two full images; all 8
pages were exercised by real native CPU fetch/writeback in the first
run, and the second matching RUN-ACK was revoked before any retirement.
There are exactly 360,461 accepted-and-ACKed typed replies in each
run, plus one deliberately accepted but unacknowledged RUN. Different
native retire counts reflect where the host completion falls relative
to the device clock plus fixed execution ticks; no comparative
instruction throughput or physical speed claim follows.

Three compiling semantic mutants were rejected: omitting the new
mandatory staging word, dropping address bit 16 in outgoing CDC
write data, and ignoring immediate target lease-request withdrawal at
the matching crossed RUN ACK. Combined lint has only existing
nonfatal TIMESCALEMOD warnings, no width/port errors. Rerunning the
unmodified ATB1 asynchronous test gave its prior exact 7,238,286 /
7,221,903 checks and 28,443,357 / 61,466,911 device cycles; ATB2
same-clock ledger also remains exact (12,261,711 checks,
360,462 typed replies, 19,476,753 logical cycles). The separate
full/wide/native project generators and explicit ATB1 Qsys source
tests pass after the isolated source-inventory fix.

[Machine-readable exact ledger](atlas_overlay_register_cdc_v2_budget.json).

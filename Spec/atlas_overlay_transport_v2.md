# ATO2: wide typed logical loader (ROMBANK9c)

The isolated eight-page instruction memory accepts a separate same-clock
transport profile. Explicit `MAX_PAGES=8` elaboration of
`Hardware/atlas_overlay_transport.sv` announces ATO2 = 0x41544F32.
Default `MAX_PAGES=4` announces ATO1 = 0x41544F31 and retains its exact
ports and behavior. Other profiles are unsupported, announce zero and
do not accept requests. This is a relative logical interface, not a physical
register address. No top, HPS, Qsys, ATB1, CDC or public host client changed.

| Quantity | ATO1 | ATO2 |
|---|---:|---:|
| Maximum physical word count | 57344 | 90112 |
| Physical word address and write/readback counts | 16 | 17 |
| Page count | 3 bits | 4 bits |
| Data/echo word | 16 bits | 16 bits |
| Epoch, sequence, capability | 32 bits | 32 bits |
| SHA digest | 256 bits | 256 bits |

Both profiles share the seven commands HALT, BEGIN_LOAD, WRITE_WORD,
CHECK_WORD, COMMIT, RUN, ABORT_LOAD and existing typed response codes.
A trusted outer lease owns the expected digest, epoch and transport
session. No authentication or physical access is supplied by the
RTL itself. ATO2's capability must be explicitly expected by a wide
client; it does not authorize an old ATO1 or ATB1 adapter to widen
or truncate data. Even a short image loaded through ATO2 is a
different protocol contract.

## Integrity and publication

The loader accepts the exact increasing physical address and stops
at 24576 + 8192 × page_count; the count is not an address. ATO2 can
represent both 0x10000 (five-page count) and 0x16000 (eight-page count).
A request with an aliased or out-of-order address revokes a held
candidate. The store is written while the CPU is held. During
CHECK_WORD, its actual synchronous readback must match the requested
word and exact count before it is folded into the SHA-256 chain.
The full image extent is always a whole number of 512-bit blocks.

Each 16-bit word feeds SHA as two bytes, low then high, with SHA words
in big-endian byte order. The final padding block encodes the exact
64-bit message length in bits: 16 × word_count. At 65536 words this
is 0x100000, and at 90112 words it is 0x160000 (2816 data blocks plus
one padding block). The concatenation uses leading 60 − ADDR_WIDTH
zero bits, the complete word count, and four trailing zeros. This
prevents the seventeenth length bit from being lost during padding.
The digest must match the externally pinned SHA before HASHED and
COMMIT; both wrong writes and consistent wrong write/check pairs
are rejected. An independently supplied digest is still required
for authenticity, not merely a calculated checksum.

COMMIT publishes while holding the CPU. RUN may generate its
response but does not release execution until that matching
response is consumed. A lease loss wins over pending commands,
compression, and even a simultaneous RUN acknowledgement,
clears the image eligibility and keeps the CPU held. A stale
epoch or duplicate sequence is rejected without changing the
current image or progress. A cold reset requires a fresh
trusted outer session. Access to the physical store requires
separately qualified software and hardware.

## Actual verification and deterministic cycle budget

The profile-specific Verilator 5.032 fixture instantiates the
actual RTL transport, synchronous instruction store and iterative
SHA core. Python hashlib produces independent digests for every
legal extent. All eight page counts, physical end of each image,
upper selector, 17-bit exact write/readback address including
0x10000, rejected aliases, invalid page counts, write-only COMMIT,
consistent high last-word corruption, lease revocation during a
high-address hash and at unconsumed RUN response are covered.

| Complete fixture result | ATO1 baseline | ATO1 current | ATO2 current |
|---|---:|---:|---:|
| Checks | 3342943 | 3342944 | 10863535 |
| Completed typed responses | 557136 | 557136 | 1843314 |
| Verified words in full passes | 245759 | 245759 | 671743 |
| Held clocks | 3538931 | 3538931 | 11676120 |
| Running clocks | 40 | 40 | 112 |

ATO1 was recompiled from the previous source and run using
the same toolchain and fixture. The extra current check
asserts port widths; response count, verified words and
both clock counts are identical. ATO2 performs different,
larger workloads; comparing total clocks as a speedup or
regression would be incorrect. The clock budget is exactly
pinned for each fixture in
`Spec/atlas_overlay_transport_cycle_budget_v1.json`; this is
a logical regression guard, not measured board frequency.
Fourteen missing/duplicate-report and counter-drift controls
prove the checker rejects a changed result.

```sh
python Tools/test_atlas_overlay_transport.py --verilator /path/to/verilator
python Tools/test_atlas_overlay_transport.py --verilator /path/to/verilator --profile 8
python Tools/test_atlas_overlay_transport2_mutations.py --verilator /path/to/verilator
python Tools/test_atlas_overlay_transport_budget.py
```

Actual unchanged ATO1 Python host on Verilator logical top
passes 344084 typed requests, three confirmed revocations
and one detected unconfirmed revocation. Existing ATB1
relative bridge regression also passes 4327928 checks,
131081 typed replies and 6820665 clocks. Both still use
the four-page variant. Next a distinct explicitly selected
ATO2 host client and real logical adapter, then an independent
wide-register/CDC/physical integration and system fit. No
hardware-programming image or eight-page SDK is released here.

Seven deliberately faulty variants compile and are then rejected by
functional assertions: capability alias, truncated target page count,
latched address truncation, truncated SHA length (at 65536 words),
ignoring expected digest (at 90112 words), RUN release before ACK and
lease loss losing priority to ACK. None is counted as a compile error
or timeout.

Generic Yosys 0.52 synthesis of both variants independently confirms
the port widths, no inferred transport latches, and 604 hierarchical
cells each before device mapping. Reproduce with
`python Tools/test_atlas_overlay_transport_inference.py`.
This is not a Cyclone V resource or timing result.

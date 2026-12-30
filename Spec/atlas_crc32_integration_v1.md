# CODE2b — opt-in top and linked native CRC integration

Follow the approved codesign sequence: CRC first, then integer arithmetic.
CODE2a added a bounded register/driver contract. CODE2b qualifies it in
three **distinct** test environments:

1. Actual flat Atlas16 top with synchronous CPU, ROM and local RAM, using
   genuine HPS loader commands and real timer IRQs.
2. Actual eight-page instruction overlay, CPU, protected bank adapter
   and independent owner/metadata fixture; not the physical board top.
3. Actual pinned functional SDK32 guest and host owner/file proof,
   with separately injected test-only CRC model. This validates
   provenance and payload, not device clock timing.

No production ROM/SDK or FPGA release, new instruction, public file
permission or official memory-map allocation. The physical board top
and eight-page profile have not yet been combined and physically fitted.

## Top decode and reset/IRQ isolation

The existing atlas16_top has an explicit static parameter
CRC_MMIO_CANDIDATE (default 0); only when enabled does the opted-in
research aperture 0x6600–0x6607 instantiate atlas_crc32_mmio. That range
remains reserved in canonical Spec/memory_map.json. Candidate select is
restricted to Hack+, outside CPU reset/loader halt, outside active IRQ
context and outside an instruction-overlay selector access. Write is
qualified by actual retirement and the existing per_write path.
The one-word peripheral cannot initiate any bus or DMA transaction,
stall CPU, or raise an IRQ. Read returns zero for disabled, Classic,
reset or IRQ context. A retiring RMW is deliberately routed to
illegal offset 7, so it faults and never masquerades as START/ABORT
or a valid CRC data word; no CPU instruction semantics were changed.

Both loader halt and board reset flush incomplete arithmetic state.
In an IRQ, the arithmetic circuit continues to finish its accepted word,
but the ISR cannot read or alter it. The foreground context is restored
by the existing precise IRQ controller. All eight candidate addresses
are rejected as overlay selector if CRC is enabled; disabled retains
the existing selectable-reserved fixture contract. No overlapping
selection or fallback silently aliasing another peripheral.

Mapping in CODE2a: 114 ALUT cells including arithmetic, 60 FF, no DSP
or M10K for the isolated endpoint/command logic; not the final top
packing/routing. The optional top decoder is additional and has not
been fitted. Physical Quartus timing and DE10-Nano test remain open.

Actual HPS-loaded top tests: 8 data inputs per profile, 32 total,
1,006,878 assertions (including per-cycle mode/reset checks).
HPS halt plus board reset during a partial accepted word; both flush.
Eight CRC transactions at each combination below; no forced CPU stores.
Genuine timer IRQ handler deliberately attempted capability read and
ABORT, saw zero and could not alter the session; 16 precise entries
and returns, 14 during CRC. Other neighbor addresses, bank register,
screen, result visibility, reserved write and illegal RMW checked.
12 selector collision configurations/192 checks, both neighbors and
disabled compatibility. Six compiling top mutants rejected (Classic
decode, IRQ decode, RMW routing, right boundary, CPU-loader reset and
overlay collision). Canonical map validator passes, existing
Tools/test_hack_rtl.py default suite has 76 PASS summaries.

| Actual top profile | Median logical clocks |
|---|---:|
| Enabled Hack+, no IRQ | 1,614 |
| Disabled Hack+ (exact software fallback) | 26,148 |
| Enabled parameter but Classic mode (fallback) | 26,148 |
| Enabled Hack+, timer IRQs in fixture | 1,702 |

Same eight inputs: 16.20× median for this no-IRQ top workload.
Includes the entire checked transfer/poll driver. Not physical clocks
from a board. See [top ledger](atlas_crc32_optional_top_v1.json) and
[collision ledger](atlas_crc32_overlay_collision_v1.json).

## Eight-page linked owner CRC

Explicit alternate CRC profile requires the cold IR2 owner build.
Default old ROM SHA256 remains
c8606ad25417408de255ee12075201dfd529b78e902848942f1b7724ea930f40.
Candidate SHA256
ccae78cc36705a778da85158f401cd6117ec0eab02001a50181b378672dbf2cf.
Both page3 SNAP_CRC and page4 WIDE_CHECK_CRC are substituted with
relocated optional routine retaining the old software fallback.
No change to verification of owner, lease, exact data, order, status
last, bank protection or cleanup. Common area remains 24,306 words;
page3 7,846 → 7,960 words; page4 2,953 → 3,067 words. First three pages
and common code are otherwise byte-exact; five specific generated
gate-target address literals change to the same relocated label.
Gate count unchanged. No extra scratch allocation.

Whole actual linked owner gate and existing followup/teardown paths
run on real CPU/overlay/protected-bank peer fixture with same external
wait model and same input states. Each device word equals the exact
relocated CRC buffer word; every actual capability/command/data/status/
result access checked, device idle at both publication and owner/query
completion. Precise real TIMER_ISR injected into the CRC, can access
only its actual timer/ACK/return words. Compare baseline and optional
absent/working on all 23 previous cases (including 256 records, 17
denied, and six positive). Same protected reads, mode, owner, lease,
return, teardown and selector checks, IRQ entry/return. Baseline
4,300,292 checks/3,971,423 retires, absent 4,302,396 checks/3,973,157
retires, enabled 772,021 checks/410,947 retires; 4,624 protected reads,
three IRQs and 40 selector requests in each. The low-case result also
includes the subsequent private query and cleanup.

| Records in accepted owner fixture | Native clocks | CRC-enabled clocks | Factor |
|---:|---:|---:|---:|
| 1 | 65,935 | 15,518 | 4.25× |
| 5 | 140,557 | 16,617 | 8.46× |
| 256 | 7,038,531 | 736,882 | 9.55× |

256 record count: identical 4,096 protected reads; 3497589 → 346745
retirements. At assumed 50 MHz, 140.77 → 14.74 ms logical model
conversion, not measured hardware time. The old owner mechanism is
never bypassed. For absent accelerator, each CRC adds six
retirements; still computes every record in software. Two accepted
records-size cases each for stuck busy, wrong returned count and
post-result status fault all fall back and preserve outcome/reads.
A deliberately wrong arithmetic result with status plausibly DONE
is denied before any grant. Six compiling owner machine-code mutants
rejected with enabled CRC: high-water comparison, CRC comparison,
status-last ordering, mode comparison, owner teardown and mode
toggle revocation. No actual request owner has been fabricated by
the CRC endpoint. See [linked RTL ledger](atlas_crc32_owner_rtl_v1.json).

## Functional host proof end-to-end

Exact pinned current private candidate HTML is rebuilt using
package_atlas_crc_owner_candidate.py: change ROM and exact gate
table, remap only shifted observer PCs for page3/page4, check old
labels and actual instruction words at file-observer sites, common and
page1 observer invariants intact. Result HTML SHA256
267776bd09cc54a55dca6d9da3476f04ebc5e275bf545453f42260584b9f675a.
This is source-only private test packaging, not a released SDK browser.
The CRC device is explicitly installed only by the functional test
adapter; normal CPU model/instruction semantics and host proof remain
unchanged. No private authority state is written by the adapter.
Count functional guest instructions, do not mix these with actual
cycle counts from RTL.

Six actual SDK32 84-record profiles: baseline, capability absent,
enabled, stuck busy during owner reread, plausible wrong CRC result,
and protected record plus its CRC both altered consistently. All
positive profiles verify the actual executable loader, owner grant,
exact directory record and LETTER.TXT file payload (36 bytes,
18 words, one sector), close, and proof revocation; identical
visible final screen, same protected reads, sector counts and staging
writes. Forcing the IRQ during actual CRC entry is included in
positive profiles. The owner window is measured from the real
native event11 activation to the completed render/grant boundary.

| Profile | Native owner functional retirements | Protected owner reads | Outcome |
|---|---:|---:|---|
| Baseline | 1,146,480 | 1,344 | Accept |
| Capability absent | 1,146,984 | 1,344 | Accept via software |
| Enabled | 114,386 | 1,344 | Accept |
| Stuck BUSY | 1,199,676 | 1,344 | Accept via fallback |
| Wrong CRC result | 2,075 | 16 | Reject |
| CRC-valid changed record | 114,386 | 1,344 | Native CRC may pass, host rejects |

The last row matters: independent host compares actual record and
file data, not merely CRC, revokes marker even if native CRC passes.
Subsequent real private query returns denial. CRC accelerates
arithmetic and detects accidental mismatch; it is not cryptographic
authentication or ownership. Fault injection cannot confer authority.
See [functional owner/file ledger](atlas_crc32_owner_host_v1.json).

## Remaining work / reproduction

The real physical top is still a different milestone. Combine the
eight-page image, reviewed CRC decode, HPS board/Qsys/driver and
physical FPGA fit/timing/pin/board tests; keep default disabled
until explicit release acceptance. Integer datapath integration
next (same optional capability/status/fallback, classic invariant)
and IEEE binary32 assessment; no assumption of FPU performance.
ZIP/DEFLATE is a future HPS software baseline/measurement idea,
not a new hardware promise.

```sh
# Exact toolchains from CODE1/2a, existing SDK32/FreeSans dependencies.
PYTHONPATH=Software/tools python Tools/memory_map.py --check
PYTHONPATH=Software/tools python Tools/test_hack_rtl.py --iverilog-root "$IV"
PYTHONPATH=Software/tools python Tools/test_atlas_crc32_top.py --iverilog-root "$IV" --report "$D/crc-top.json"
PYTHONPATH=Software/tools python Tools/test_atlas_crc32_overlay_collision.py --iverilog-root "$IV" --report "$D/collision.json"
PYTHONPATH=Software/tools python Tools/test_atlas_crc32_top_mutations.py --iverilog-root "$IV"
PYTHONPATH=Software/tools python Tools/test_atlas_crc32_owner_rtl.py "$FONT" --iverilog-root "$IV" --report "$D/owner.json"
PYTHONPATH=Software/tools python Tools/test_atlas_crc32_owner_rtl.py "$FONT" --iverilog-root "$IV" --mutations
PYTHONPATH=Software/tools python Tools/package_atlas_dos_file_proof_candidate.py "$SDK" "$FONT" "$D/base"
PYTHONPATH=Software/tools python Tools/package_atlas_crc_owner_candidate.py "$D/base" "$FONT" "$D/opt"
PYTHONPATH=Software/tools python Tools/test_atlas_mount_metadata.py "$D/base/APPS32.IMG" "$D/base/ALT.IMG" "$D/vectors"
PYTHONPATH=Software/tools python Tools/test_atlas_native_app_proof_vectors.py "$D/base/APPS32.IMG" "$D/vectors"
python Tools/test_atlas_native_stage_vectors.py "$D/vectors"
node Software/simulator/test_crc32_owner_host.cjs "$D/base/candidate.html" "$D/opt/candidate.html" "$D/vectors" "$D/host.json"
```

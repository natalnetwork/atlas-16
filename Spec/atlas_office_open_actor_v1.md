# AON1: native OPEN actor, ordinary scheduler to same CPU file import

Status: isolated source co-simulation only. The new exact candidate
is not a released ROM, physically mapped register, storage grant, or
FPGA board test.

## Dedicated actor authorization

The AOD2 continuous dialog path used explicit cold-PC and legacy native
grant RAM fixture writes. AON1 removes both from this path. It builds on
AOL1 ordinary scheduler read/branch/entry proof and adds two exact
private actor status reads at protected page-2 PCs. The controller
issues a one-shot entry permit only for the exact typed selected-job
and independently observed post-rearm context/transport grant. The
separate receiver is exposed to the admitted lifetime only while its
live context and grant match; mismatch or withdrawal masks it
combinationally. The native actor read is valid on a pure retired
protected access, exact relative address and page 2, outside IRQ.
Entry actor read precedes return actor read; no replay or out-of-order
access. Delivery requires both reads plus the exact old context,
grant, and new bank, then withdrawal and joint drain before reuse.

The new native context no longer requires old owner-published legacy
grant RAM. It requires all those marker/owner/request/mode/mount
words clear (3254, 3341, 3527, 3528, 3529), prior metadata phase
0 or inert 4, matching actual active/highwater owner, GUI mode 2,
the other original gate/foreground/no-pending-work guards, and a
dedicated read-only actor proof. The existing native AFSB receiver,
echo, retimed metadata/result and import checks are preserved.
The actor proof is not a general purpose authorization and does
not permit a write operation. The actor status word is never preseeded
in guest RAM.

## Exact source build

New fixed ROM SHA-256
`28276ebd4a3773545de98b4823f3d6187e41a5b7813f87aa4cb92c965b1d481c`.
Prior AOL1 and ADPH1 (and earlier pins) remain unchanged.
Common ROM 24,575/24,576, page0 8,191/8,192, page2 6,903/8,192,
67 far gates unchanged. Private test offset 26345 scheduler status
(PC1195) and 26346 actor status (page 2 PC28131/31193) are not
canonical allocations. Cold common entry 22990, receiver entry 28975,
common delivered 23358. Exact native key observation PCs are +4 from
the ordinary AOL1 scheduler insertion; the held rearm boundary is
explicit KEY_POLL, not the instruction preceding the key read.

C AOI1, ADP1, AOR1, AOW3 and AOD1 use their explicit AON1 fixture
constructors with the code pin selected inside the constructor, not
a supplied hash or a generic override. Prior constructors keep
their original behavior. The result and dispatcher hold their fixed
per-instance pin. Wrong-pin observations reject without consuming
a bus transaction for the new ROM. Typed read-only guarded route
and prior receipt are the same actual C components as AOD2.

## Co-simulation boundary

Initial ordinary app/KEY_POLL state, host grant installation/echo,
and the independently typed selected-job offer are still synthetic
fixtures. The offer is forwarded after the actual successful guarded
C selection, checked against actual native result/notice rearm,
ordinary native scheduler state and live transport/echo. The
scheduler itself executes the actual ROM branch, no assignment
of the cold entry PC. No fixture changes legacy native grant words,
application banks, data payload or framebuffer. Actual retired
actor reads, actual synchronous CPU/overlay, real AFSB request and
reply, actual AOW3 CDC/C witness, typed guarded file import and
ordinary pixel-exact redraw are checked. The memory-bank aperture
and video remain functional test models; underlying bank-window
and IRQ separate tests are not physical timing qualification.
The HPS selected-job crossing still needs its actual CDC and
production owner/receipt/grant adapter. User files and hardware
remain untouched; no SAVE, canonical address allocation, Quartus
or board acceptance is implied.

Reproduction uses the checked synthetic projection dumps from
Spec/atlas_office_open_dispatch_v1.md. Append `--aon1` to the
existing `--continuous-open` actual dialogue test for each profile
with the three clock ratios 7:5, 3:11, 11:3. Run the pinned C client
unit tests with `--aon1-fixture` (dispatcher additionally
`--dispatch`); run Tools/test_atlas_office_open_actor.py with
`--mutations` and Tools/test_atlas_native_office_open_actor_link.py.

## Verified results

| Profile | Ratio | Checks | Retirements | AFSB words | AOW3 queries |
|---|---|---:|---:|---:|---:|
| Calc | 7:5 | 1,666,333 | 4,164,096 | 2,064 | 15 |
| DB | 3:11 | 1,593,524 | 3,086,046 | 2,064 | 15 |
| DB2 | 11:3 | 1,595,220 | 3,081,315 | 2,064 | 15 |
| Total | | 4,855,077 | 10,331,457 | 6,192 | 45 |

One earlier 7:5 DB path also passed before the actor register was
moved to the reusable scheduler controller. Actor unit: 98 checks,
ten compiling mutations rejected. 12 actual instruction-model cold
context checks, two admitted and ten rejected. AOL1 old scheduler
245 checks and 23 mutations; actual old linked 3 cases and exhaustive
131,072 range checks unchanged. AOI1 70 observations, ADP1 59,
AOR1 261 (three clock ratios), AOW3 90, guarded dispatcher 3 jobs/18
frames plus 24 fault/replay cases and 2 terminal non-OPEN outcomes.
Cross-pins reject without bus access; old C/RTL units pass too.
All five fixed-pin C objects compile Cortex-A9 hard-float with
warnings as errors; not physical test. Previous ADPH1 split DB
two-session regression 1,620,282 checks/1,599,815 retirements and
existing SAVE refusal unchanged. Files and physical media unchanged.

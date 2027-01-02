# ADR2 repeated native dialog lifecycle (source-only)

ADR2 connects the ADR1 clean coordinator to release-aware capture,
hot metadata admission and native modal admission, using explicit
opt-in parameters. The previous single-dialog profiles keep their
default-off behavior. The ADPH1 ROM pin is unchanged:
`8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02`.

## Contract and boundaries

- The exact staged capture and modal-entry witnesses authorize one
  coordinated stage release. Capture goes to RELEASED, exposing no
  further staged data, while admission retains the release provenance.
- The native protected ROM may perform its post-selection close-context
  check while a key remains held. Before the first scrub write, the
  only exceptional page reads are the two exact ROM retirements for
  owner (3620) and active bank (3623), with values bound to the admitted
  context. The exception ends before the first scrub readback; all
  115 scrub words still require ordered zero writes and zero readbacks.
- Trusted result ACK requires the actual scrub, corresponding independent
  choice and relinquished gate. The coordinator waits for AOI1 and ADP1
  joint clock-domain drains, then acknowledges the exact original notice.
  Scope rearm follows only observed notice clear; no global reset or
  reset of C nonce state is involved. Serial/ticket high-water and the
  boot/generation epoch survive. Refusal, stale serial/ticket, premature
  rearm/release or missing proof fences instead of recycling authority.
- The scheduler-boundary hold and HPS post-publication confirmation
  in the integration test are explicit *fixture* mechanisms. Production
  still needs exact independently bound, synchronized implementations,
  canonical address/clock constraints and fail-closed recovery.

## Reproduction

Run `Tools/test_atlas_native_office_dialog_repeat_cosim.py` with the same
pinned GNU FreeSans font and Icarus toolchain as ADPH1. `--profile`
selects 1=Calc, 2=DB, 3=DB2; `--ratios` selects relative HPS/CPU clocks.
The test loads the actual protected synchronous CPU ROM, seeds only
the initial app state and graphics fixture, uses actual ordinary key
dispatch, the actual native CPU, actual AOI1/ADP1 C clients and RTL CDC,
ordered stage capture, real retired GUI parsing and choice, exact
native scrub, acknowledgment and rearm without resetting those clients.
The independently implemented SV video MMIO model simulates bounded
rectangle fills and back-buffer writes; it compares every displayed
word with independent raster oracles and checks all application/font
bank words. It is not synthesized GPU, real DDR latency, scanout or
HDMI evidence. No file dispatch, file permission, physical address,
physical grant, board or media action is present.

## Regression found by full retirement

A previous projected GUI trace omitted ordinary read-only accesses.
Actual CPU co-simulation exposed a rejection at PC 32705, address 3620
during the protected close-context check, after choice and before
scrub. ADR2 adds only the exact two value-bound read exceptions and
tests wrong PC/value and read after scrub starts; a generic read window
is not enabled.

## Verified results (2027-01-02)

| Profile | HPS:CPU clock ratio | Dialogs | Checks (cumulative) | Actual CPU retires |
|---|---:|---:|---:|---:|
| Calc | 7:5 | OPEN, SAVE | 1,635,398 | 2,118,341 |
| DB | 3:11 | OPEN, SAVE | 1,619,598 | 1,595,463 |
| DB2 | 11:3 | OPEN, SAVE | 1,620,492 | 1,578,619 |
| Total | | 6 | 4,875,488 | 5,292,423 |

All six row selections, two exact 104-word catalog captures per
profile, one release/notice ACK/rearm per session, native scrub and
application restoration pass. The original held F6/F7 does not select;
release, down, release, Enter comes through actual CPU retirement.
AOI1 C nonce sequence 1,2 and ADP1 C nonce sequence 1..420 are
continuous independently for each two-session run. Seven full
204,960-word display comparisons per profile pass, including initial
app, each initial and changed selection, and restored app. All
28,672 application/font bank words are unchanged after each dialog.

Targeted lifecycle units: capture 2,643, hot scope 97, modal admission
643 = 3,383 checks; legacy defaults 618+107+440 = 1,165.
Original ADPC1 9 cases / 246,285 checks and ADPH1 10 cases /
1,073,771 checks pass independently. No new ROM words, actual file
effect, physical DDR, or timing claim.

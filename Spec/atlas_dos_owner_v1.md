# DOS1e — kernel-issued ATX3 application owner

**Source-only candidate**, composed on exact SDK32/0.39 + DOS1d3b +
GFX1e. No public SYS file ABI, physical MMIO or trusted external
media lease is introduced. Previous fixture profile is unchanged.
The new private candidate derives owner from the native scheduler
rather than the caller's claimed word. This is native kernel policy
under serialized trusted ROM execution, not a proof of global
hardware privilege or DMA isolation.

## Actual lifecycle

```mermaid
flowchart TD
 A["Application start"] --> B["Revoke old owner"]
 B --> C["ATX3 executable validated"]
 C --> D["One-use launch receipt"]
 D --> E["Issue next nonzero owner"]
 E --> F["Live application event phase"]
 F --> G["Private DOS gate stamps owner"]
 F --> H["Exit or remount"]
 H --> I["Revoke owner and handles"]
 I --> J["New launch uses new generation"]
```

- Actual `SHELL_APP_BEGIN` revokes the prior owner. Only the successful
  validated loader's `SHELL_APP_LOADED` path sets the one-use launch
  receipt. Native `SHELL_APP_START_MODE` consumes it before the
  actual START event, requires valid ATX3 and requested mode 1/2,
  verifies that no owner or lifecycle gate is already active,
  increments the private 16-bit high-water mark and publishes active
  owner last. Direct jump to START_MODE without the receipt fail-stops;
  missing-font abort clears the receipt. No caller-supplied ID.
- Owner is unchanged by key/mouse events, F1 presentation mode changes
  and native Writer font menu. Actual `SHELL_APP_RESTORE` (normal exit
  or event failure), `SHELL_APP_ERROR`, `SHELL_APP_QUARANTINE`,
  `FS_HEADER_BEGIN` (new shell mount) and global FAIL revoke the
  owner. Lifecycle gates preserve D and use six checked fixed common
  continuations; no request-provided return PC. Active owner is
  invalidated before any handle visibility. Slots, results and
  derived extent/ARM are cleared; mount snapshot itself and iterator/
  file token high-water marks survive an ordinary app exit.
- Generations are 1..65535 during one coordinated **cold** lifetime.
  Exhaustion denies future DOS ownership (active=0) without wrapping
  or blocking ordinary ATX3 launch. Cold bootstrap clears generation,
  active owner and one-use receipt and disarms the external fixture
  lease. **Nonreuse across physical cold reset is not claimed**;
  requires trusted boot/session/lifetime provider. ATX1/ATX2
  one-shot, monitor and native BASIC do not acquire this ATX3 owner
  in this candidate.

| Candidate RAM | Purpose |
|---:|---|
| 3610 | active owner, zero means unavailable |
| 3611 | own high-water generation, never reset on ordinary exit |
| 3612–3614 | fixed common continuation, saved D, lifecycle busy |
| 3615 | one-use validated-launch receipt |

Static direct-literal collision check across actual GFX1e parts,
not a new global RAM allocation. Lifetime/geometry of owner gate
disjoint from GFX scratch3603 and existing DOS-private words.
Source code is [atlas_dos_owner.py](../Tools/atlas_dos_owner.py).

## Bound private QUERY / FILE

Only the explicit fixture-only gate may currently exercise this
service. New profile checks active generation equals its high-water,
launch receipt consumed, actual live native scheduler key-wait phase
RAM155=14, executable-valid RAM2785=1 and actual committed mode
RAM2805 in 1/2. If not live, deny with status5 and no new directory
or file sector request. Starting the app can allocate the identity,
but there is no public file SYS inside START/event yet.

Both private QUERY owner RAM3301 and FILE owner RAM3531 are overwritten
by the trusted current generation, ignoring the supplied owner word.
Handle/token/op/index/mask are still validated by the preceding gates;
no raw extent is exposed. QUERY op4 arbitrary teardown is denied
(status9); the lifecycle controls teardown itself. Owner identity and
live phase are revalidated at QUERY after iterator and after protected
match; file match and stage readiness checks also revalidate owner
and retained slot owner. This closes the old caller-selected-owner
fixture path for the newly linked profile.

The existing actual HAL may still be driven only by the fixture
supervisor. Pending FILE state=1 is **not abandoned** by a lifecycle
transition. If attempted, active owner is revoked and execution
fail-stops without clearing file state or HAL command/phase; no new
guest or result. Likewise pending owner mismatch and fatal gate
retain pending state and deny further guest execution. This is a
fail-closed stop, not a working global async scheduler or
device-reset/drain recovery. The physical outstanding HPS operation
cannot be declared retired. Proper cooperative cancellation/drain
remains a separate prerequisite before public async SYS and writes.

## Implementation and tests

New linked SHA256
`fde971e96693abf092189c1426e01f9b2ab58d79c1e3c78c9383fd7a24403cc9`.
Common 24,442/24,576 words (**134 free**, previously 494); page3
7,528/8,192 (664 free), other pages unchanged. Prior GFX1e source
pins pass before explicit lifecycle hooks; renderer unmodified.

- Native actual linked parser/protected banks + HAL: all four
  original instruction selectors, absent/wrong scheduler phase
  denied with no read, actual validated launch, arbitrary claimed
  owner stamped, match/read/odd EOF and exact result, private
  request teardown denied, real scheduler exit clears handles,
  subsequent generation rejects stale token, generation exhaustion
  and cold disarm. Direct unarmed issue, withdrawn owner during
  protected record read and lifecycle entry during pending HAL
  fail-stop. Six targeted native mutants detected: unarmed issue,
  wrap, unstamped owner, phase bypass, withdrawn owner recheck,
  abandon pending HAL; independent late recheck catches stamp and
  phase mutations before result publication.
- Actual synchronous logical CPU, overlay store, bank adapter,
  sector MMIO/transport over fixture HPS tokenized register port:
  eight cases, four selectors; complete file sizes 0/1/513/4096,
  four additional real queued HPS requests at pending teardown,
  preserve request/phase/state, no resumed guest. 73 file calls,
  11 complete file sectors, 2,816 indexed reads/writes, 2,819
  verified WP reads; 989,017 retires, 2,088,205 checks, 152 IRQs
  returned. No board, no external process or live data.
- Real extracted SDK32/0.39 Node and Chromium: actual valid
  Counter/Writer/WOPEN launch, missing and corrupt app do not
  issue, owner unchanged across F1, key and native Writer font
  menu, close/mount no stale handles; actual emulator exhausted
  generation cannot wrap (fixture high-water placement). Original
  disk unchanged; no media lease given to browser.
- GFX1e on combined source: 57 actual RTL guard cases,
  304,602 checks unchanged, functional Counter no-op same counts,
  actual Writer key/mouse/font mode, native language and desktop,
  automatic startup and original examples pass.
- Existing Icarus nonfatal constant-select warning. Source-only
  candidate, no FPGA fit/flash, physical kernel, disk-write or
  public file authorization claim.

### System clock ledger

[176 actual RTL gate/lifecycle measurements](atlas_dos_owner_cycles_v1.json)
using identical deterministic protected DDR fixture. These are
absolute new owner routine costs, not a claimed speedup over the
old caller-provided fixture. From entry to correct fixed return,
including IRQ for QUERY/FILE; exclude host delivery/setup.

| Operation | Measured clocks | Retires |
|---|---:|---:|
| Issue after validated loader, all four selectors | 152 | 76 |
| Issue exhausted, no owner | 144 | 72 |
| Revoke active owner | 334 | 167 |
| Private query, absent/invalid owner phase | 580–644 | 290–322 |
| Successful query OPEN | 2050 | 1025 |
| Match STEP, protected record | 31,352–31,700 | 15,591–15,765 |
| Verified file word FETCH | 2311–2330 | 1142–1152 |

The ledger includes protected DDR requests and IRQ returns; no
elapsed real storage latency claim. The actual host sector
delivery is excluded from FILE gate clock measurements. See the
[performance contract](atlas_rom_performance_v1.md).

```sh
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/test_atlas_dos_owner.py /path/FreeSans.ttf
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/test_atlas_dos_file_integration_rtl.py /path/FreeSans.ttf --iverilog-root /path/iverilog/usr --owner-profile --report /tmp/owner-cycles.json
```

## Remaining path to usable AtlasDOS

The native scheduler now provides a local application owner, but
tests that read file data still separately supply an immutable
metadata lease and place the actual validated-loader continuation
in the real CPU fixture. The real browser lifecycle tests do NOT
grant that lease. Ordinary executable LOOKUP still revokes the
private staged snapshot per DOS1d1; an actual immutable media
provider and proof that a verified snapshot may survive a
read-only executable lookup are prerequisites to enabling real
app file access. Also establish safe async sector drain/owner
cancellation, reserved SYS/user ABI and persistent transactional
writes. Never grant a raw sector or actual board memory address.

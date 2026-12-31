# AES2c — isolated banked Window descriptor transport

Next integration gate after AES2b. Only candidate banks 220/221, no physical
DDR reservation or current SDK change. Each bank holds 66 words (4×16
descriptors, last handle and active handle) plus unsigned additive checksum
word66. The native object core still uses its verified local workspace,
but that workspace is staging and is reloaded from authoritative bank on
every call. Capture64..79 is transient phase-local scratch and its final
combined allocation/lifetime remains separate. Two alternating snapshots
ensure a failed write cannot replace the last authoritative table.

Fixture adapter RAM148 state0/uninitialized,1/ready,2/quarantined; RAM149
active A/B selector (0/1); private scratch150..161, previous bank selector
and core return status. Prior DATA BANK_CTRL may be any valid 0..32767
selector except either reserved table bank, protected or not. Save it,
verify all bank selections/readback. Cold INIT is allowed only at state0,
initializes A and verifies zeros incl checksum under write protection,
then restores prior selector before publishing ready. CALL requires ready,
valid active bit and acceptable prior selector: select protected active,
load and check sum before executing native core, restore original selector
before executing core. Core's status is private until final adapter return.

Successful semantic mutations (CREATE, OPEN, changed flags/min, actual
maximize, DELETE, SET_RECT, changed RELEASE) commit ascending full inactive
snapshot + sum, select protected inactive and read every word to compare
exact local result; only after verified selector restoration publish the
new active bit and public status. GET, probe, drag preview/cancel, rejected
calls, no-op property writes and unchanged release require no external
writes or publication. Read failure, selection failure, checksum mismatch,
or readback mismatch restore original if possible, keep prior authoritative
bank and quarantine state2; status8 and zero output fields. If prior
selector cannot be restored, trap in native fail-stop loop status9, no
false success. No auto-repair or silent reset. Additive checksum is bounded
integrity check, not cryptographic or a physical fault-tolerance guarantee.
The working local snapshot can be used by the same trusted caller while
its phase exclusively owns it; this fixture does not yet allocate or
protect actual managed app RAM. A later combined gate must enforce
ownership and timer-only IRQ, and bind actual renderer/physical device.

Tests: independent AES2b oracle (full corpus) with deliberately poisoned
local staging before each call; protected bank model verifies selector
and every data address, unchanged inactive for nonmutation, complete
write/readback and last status. Inject select/read/checksum/write/restore
faults; preserve old authoritative snapshot or failstop. Synchronous actual
CPU with fixture bank adapter if time allows; no FPGA data claims.

## Realized proof and limits

Cold initialization also clears the 16-word transient capture before
publishing state1. The native source adapter changes the core status writes
to a private word160; RAM41 remains unaccepted until selector restoration
and (when needed) snapshot verification. The old AES2b image is unchanged.
Source SHA pinned, candidate private adapter adds 526 instruction words
(2526 -> 3052 core+transport). This is not a linked allocation; fit
banked core/transport and drawing separately if necessary.

All 3296 independent actual native operations from AES2b, deliberately
poisoned local descriptor scratch every time: 699 mutations committed,
2597 calls no external writes, 267665 protected reads, 46833 inactive-bank
writes. 7418232 guest retirements vs 1959125 native core alone. Additional
four original-selector success tests; 13 functional fault/denial cases
including source checksum, selection failure, inactive write/readback,
reserved prior selection, cold verification and unverifiable restoration
trap. Three compiling mutants rejected (write active, omit sum check,
omit readback check). Actual synchronous CPU/atlas_cpu_bank/
atlas_bank_window with delayed peer repeated all 3296 calls and 699
commits: 6486590 assertions, 7421874 retires,18055142 modeled clocks,
267799 reads/46901 writes including init and injected fault. Actual
backend response error on first inactive write stalls/failstops before
public status or selector publication; old authoritative table intact.
The peer is not physical HPS DDR.

The same standalone native browser fixture built with `--transport`
executed 52 exact states with pixel hashes, geometry, revisions, capture,
MODE requests and screenshots identical to AES2b; actual underlying active
protected bank table and additive checksum inspected after every state.
Complete interactive sample 5872206 vs 5631051 guest instructions (+4.28%),
clamped unchanged preview 1882 vs 674. Full-table transport is intentionally
conservative; profile a protected phase-local active record cache after
real ownership/allocation proof before avoiding repeated 67-word reads.
Neither this model nor the checksum establishes physical integrity against
arbitrary corruption. No actual FPGA or linked Calc/Editor/Writer release.

[Exact budget](atlas_aes_window_transport_cycles_v1.json).

### Reproduce
```sh
export PYTHONPATH=Tools:Software/tools
python Tools/test_atlas_aes_window_transport.py
python Tools/test_atlas_aes_window_transport_mutations.py
python Tools/test_atlas_aes_window_transport_rtl.py --full --out /tmp/rtl.json
python Tools/package_atlas_aes_window_drag_preview.py FreeSans.ttf /tmp/window-banked.html --transport
python Software/simulator/test_atlas_aes_window_drag_browser.py /tmp/window-banked.html --font FreeSans.ttf --chromium /path/to/chromium
```

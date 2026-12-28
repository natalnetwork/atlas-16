# M6n2d7b — retained FPGA administrative owner and restart view

The separate 195/397-bit admin CDC and NIC-clock supervisor already
preserve accepted replies across ordinary loss. They previously relied
on a trusted service to maintain a monotonic 64-bit command ID. A
killable HPS userspace process is a poor sole owner of that state.
Keep a small retained FPGA owner in the admin source clock `a_clk`,
not in the ordinary or HPS-only reset domain. A filesystem counter
would require atomic durability and uncertain-send recovery; reading
the NIC epoch is not enough because it does not expose the ID high-water.
The FPGA owner serializes both assignment and reconciliation without
requiring persistent storage writes for every request.

This is an isolated synchronous endpoint, not the physical register
adapter, authenticated OS service or a real peer-reset proof. Inputs
are already coherent, trusted and source-clock synchronous. No
network, HPS MMIO address, boot configuration or board profile changes.

## Lifetime and ingress

A coordinated full-system reset samples `boot_lifetime`, a trusted,
nonzero 64-bit external token unique for each full FPGA/NIC lifetime.
Provisioning this token and proving uniqueness across power loss are
external obligations; epoch 1 alone cannot distinguish lifetimes.
Zero or a subsequent changed token causes sticky identity lockout.
An already accepted command or reply is not erased by a changed token;
the ingress remains closed until a coordinated reset. No lifetime is
minted by this module.

`ingress_fence` is a trusted synchronous level from a future
protected HPS bridge/service-migration adapter (including every HPS
reset and service replacement). It overrides all ingress admission
and retirement. The 64-bit ingress generation begins at 1 and advances
once on each assertion after startup. Consecutive overlapping fences
count as one episode; a new service may not become active during the
same fence. At generation saturation the next assertion permanently
locks ingress until coordinated reset. Stale offers from a prior
generation or lifetime have no effect. Both offer and retire require
a low-valid edge after any fence, so continuously held pre-loss valid
cannot execute even if the adapter changes its fields. The adapter
must atomically discard partial register staging and block old
writers; these are not implemented by a single synchronous port.

The input service supplies `access_lifetime`, `access_generation`
with each offer or retire. These tags are not authentication; they
are checked **in addition** to trusted exclusive ingress. The owner
exports the current lifetime and generation, highest allocated ID and
a read-only reconciliation view. Only the future protected adapter
may expose them to its authorized service. Read-only observation
does not pop any slot or certify that the NIC is drained.

## One retained command, one immutable result

| State (view_state) | Meaning |
|---|---|
| 0 IDLE | No active command. Most recent retired snapshot retained if any. |
| 1 OFFER | Accepted local command pending CDC acceptance. |
| 2 WAIT | CDC took command; awaiting real keyed response. |
| 3 REPLY | Full real response retained; exact retirement needed. |
| 4 FAULT | Wrong reply key or reserved result; hold request, fail closed. |

Input offer includes `offer_epoch`, `offer_arg`, `offer_op` and
`offer_expected_last` (the last allocated ID observed by the
service). `offer_valid && offer_ready` is the sole allocation
edge: increment `last_id`, capture immutable request
`{epoch[63:0], ID[63:0], argument[63:0], op[2:0]}`.
The initial last_id is zero. IDs are never reused in the
coordinated lifetime, even if the downstream verdict is STALE or
REFUSED. All-ones is the final legal ID; no wrapping or further
allocation. A retransmitted earlier offer cannot be admitted with
its earlier expected-last, even after the result was retired.
If an accepted offer's acknowledgement is lost, the replacement
service reconciles the retained key/result; it must not issue an
equivalent fresh command with a newly guessed expected-last.
No automatic retries.

Downstream command_valid/ready transfers exactly one retained key.
Its valid and all fields remain unchanged until actual take.
Fence neither changes an accepted offer nor prevents
command or response transfer, because admin transport is retained.
For initial discovery the service can submit STATUS with epoch=0,
argument=0 and its allocated **nonzero** ID: the existing supervisor
must return keyed STALE with the current epoch and snapshot, without
consuming a NIC-side ID. The FPGA high-water still advances, which
is safe. There is no independent asynchronous epoch bus.

Actual reply must echo epoch, ID, argument and opcode exactly,
and have a defined result (0,1,2). It is stored as the complete
397-bit vector unchanged. Invalid reply results in FAULT; the
owner cannot manufacture a success or accept any new command.
A response received during ingress fence is retained. The
replacement service can retire the response from a *current*
lifetime/generation with exact `retire_key[194:0]` only.
`retire_valid && retire_ready` moves REPLY to IDLE without
erasing the last key/result (read-only history remains until next
accepted offer). Repeated retirement cannot affect a later
transaction. A locally empty slot is not a NIC drain or proof
that an old external packet was never sent. Last result is a
snapshot and not live state. If another accepted offer overwrites
the retired history, older transactions cannot be reconstructed.

```mermaid
flowchart LR
  H["Trusted service ingress<br/>lifetime + generation"] --> O["Retained owner<br/>last ID; one offer"]
  O -->|"195-bit immutable key"| C["Admin CDC"]
  C --> N["Actual NIC supervisor"]
  N -->|"397-bit real verdict"| C
  C --> O
  O -->|"read-only request / reply / state"| H
  H -->|"exact retire key"| O
  F["Independent ingress fence"] --> O
```

No fabricated peer-reset proof. New service admission requires
a trusted physical adapter, independent external isolation/drain
proof for ABORT/OPEN, and handling replacement of a service that
stops without HPS reset. After full FPGA reset the service must
obtain the actual new authenticated lifetime; old leases must
remain invalid. If the token or fence cannot be trusted, keep
ingress closed rather than guess.

## Verification plan

Test-first isolated owner with controlled synchronous endpoint:
allocate and stall offer; fence before take and after take; hold
response through loss/replacement; full-key mismatched response
and retire; old lifetime/generation and expected-ID replay;
held stale valid; retained history after lost retire observation;
reserved result, zero/changed lifetime, full-width boundaries
for ID and ingress generation. Check netlist for latches, loops,
undriven signals. Then integrate actual admin CDC/NIC in the
next stage and audit new clocks/reset boundaries.

## Offline acceptance (28 Dec 2026)

`python Tools/test_ne2000_admin_owner.py --mutations --yosys yosys`
(Icarus 12.0 / Yosys 0.23) passed 3,121 explicit comparisons,
265 wire command takes and 265 wire responses from a controlled
test endpoint, including 256 high-entropy round trips and repeated
ingress fences before/after take and after reply. Wrong lifetime,
generation, stale expected-last, held stale offers/retirement,
all four wrong full-width echo fields, reserved results, wrong
retire key, retired history, unexpected lifetime changes, zero
lifetime and saturation all checked. Boundary counters reached
by testbench-only forcing, not a production backdoor. Nineteen
deliberate defects rejected. Generic synthesis no undriven nets,
combinational SCCs or latches. Existing HPS loss monitor
(147 checks, ten mutants), actual admin CDC (4,238 checks, nine
mutants) and actual three-clock NIC (126,863 functional and
306,119 correspondence checks) regressions pass separately.
The owner is not yet connected to that actual NIC. Existing
RX-plan Icarus constant-select sensitivity warning is unchanged.

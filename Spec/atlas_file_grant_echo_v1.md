# DOS2v: read-only echo snapshot for independently bound file grants

Source-only CPU-clock RTL candidate, not a physical address allocation,
CDC solution, deployable HPS driver, storage authorization or public
ABI. It fills one narrow gap between DOS2u's prepared but unarmed native
BEGIN and the already demonstrated private DOS2q transport. A host
adapter must supply coherent authenticated CPU-domain signals after
a successful atlas_sup_bind and independent transport arm. The module
cannot perform either action.

## Contract

- Current authenticated transport tuple is boot64, opaque lease64 and
  owner16, with live/armed/fenced/reset indicators. The host offer repeats
  this tuple and adds the actual grant epoch32 returned by the trusted
  C bind. Inputs must be coherent in the CPU clock domain. No guest
  event, filename, typed descriptor or writable CPU register may be
  used as trusted input. Real crossing from HPS and production witness
  remain separate qualification tasks.
- Accept one offer only when unlatched, live, transport armed, unfenced,
  exact matching nonzero tuple/epoch and newer epoch within the same
  current boot. Host install ready is the sole acceptance condition.
  Never overwrite a live grant. Revocation, CPU reset, fence or mismatch
  hide immediately and scrub the local tuple on the next CPU edge.
  Retain last accepted boot/epoch through CPU reset and ordinary revoke.
  A whole hardware reset clears it; durable fresh boot and prevention
  of returning to an older boot remain trusted supervisor requirements.
- Guest sees read-only words: 0 valid=1, 1 owner, 2..5 boot low word first,
  6..7 epoch low first. Opaque lease is never exposed. Outside active
  granted scope or on wrong mode, IRQ, unselected, nonread or dual
  read/write intent, result zero. Repeated reads are side-effect-free.
  The native scope must be derived from an exact pinned PC and completed
  job/owner witness, not a guest-provided boolean. The echo is not
  authority and cannot generate transport command or arm signals.
- Future native consumer reads only within independently trusted scope
  and checks valid/owner and a coherent tuple before and after the
  bounded read. Loss of lease/owner must deny, not silently resubmit.
  Any transport operation still uses the existing independently bound
  owner/lease and C admission.

## Evidence and budget

Icarus real RTL: 224 directed checks; 4,096 deterministic randomized CPU
edges / 8,192 pre/post checks against independent tuple-state oracle,
365 installs, 360 revocations and 104 nonzero pre-edge reads. Fifteen
compiling mutations rejected (live/armed/fence, three tuple echoes,
zero epoch, replay and replacement, owner mismatch hide, scope/IRQ/RMW,
opaque lease exposure and history on CPU reset).

Generic Yosys synthesis with ABC LUT6: 399 LUTs, 274 flip-flops,
zero reported SCCs. These are generic structural counts, **not** Cyclone V
ALMs or physical Fmax. No measured latency increase to the old ROM
because this is not yet linked. The duplicate tag registers are a
conservative isolation prototype; future production integration should
measure reuse of existing transport-owned tag storage versus separate
snapshot, without weakening coherent identity/revocation. No actual
physical memory or media access. Next: connect the CPU-clock coherent
offer to verified native prepared-job scope and existing AFSB,
exercise real native BEGIN through the C peer, then transaction/receipt
binding with CHUNK and terminal handling.

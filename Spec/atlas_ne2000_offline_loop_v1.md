# M6n2d11a — single-slot offline diagnostic TX-to-RX loopback

The production C frame service can expose an immutable TX snapshot and
record a separate definitive local sink result. This offline backend is
one fixed-size **in-memory loopback queue**, without opening any socket,
network interface, raw device or physical HPS memory. It is intended for
simulation and diagnostic tests only, not a Linux gateway driver.

One explicitly established generation/session and serialized owner is
required for the loop and the same frame service. This does not create
trust: the independent actual provider and fresh session are external
prerequisites. A changed identity or service fault quarantines the queue;
no replay or new owner can be implied by clearing C memory. A monotonic
64-bit actual source ticket high-water rejects reuse (sticky fault).

1. Start TX through the guarded helper only if the one queue is empty.
2. At frame service TX_HANDOFF, copy the exact immutable frame once into
   the empty slot and commit its actual nonzero, fresh ticket. This is a
   definitive **local queue acceptance**, not network delivery.
3. Record definite local success to the frame service once, so the real
   guest NIC may acknowledge that local sink. If recording unexpectedly
   fails after acceptance, retain the queue and fault. A full slot is
   BUSY, with no second enqueue. No synthetic send acknowledgement.
4. After the same serialized service finishes actual TX completion, call
   the explicit queue-to-RX transfer. It is BUSY while the service still
   owns TX; on successful RX queueing the service has copied the data and
   the slot is cleared exactly once. `TRANSFERRED` means only local
   ownership transfer, not actual guest RX success. A later guest RX
   rejection/fault drops that packet instead of replaying it.
5. The ordinary frame service performs RX COMMIT, views the actual result
   and separately ACKs it. Only the later actual NIC RX code7 and guest
   SRAM/IRQ/CRC evidence establish successful local guest reception.

A fresh external ticket cannot be accepted into a full queue. Identity
loss, no remaining fresh RX sequence, malformed or reused ticket, or
frame service fault causes sticky failure. Queue bytes can be retained
for authorized diagnosis but cannot be sent again by this object.
This code deliberately has no physical timing, Ethernet delivery,
concurrent provider, socket retry or external timeout claims.

## Evidence

196,407 exact C bus/state assertions through production TX, queue, RX
and completion logic: local copy, no duplicate, full queue BUSY,
serialized guard, actual result ACK, monotonic ticket, authority loss,
RX exhaustion and occupied-queue quarantine. ASan/UBSan pass with leak
detection disabled because the sandbox prevents LeakSanitizer (no dynamic
allocation). Actual three-clock NIC C/RTL test transfers guest TX bytes
back into actual guest RX SRAM through this explicit offline queue and
checks header, payload, FCS and IRQ. Real ETH0 backend, physical clock/
timing and safe authorization are distinct open gates.

Final extended actual logical stress PASS 6,781,012 checks including
3 guest RX/FCS frames, maximum-length RX/TX, 1,694 immutable TX bytes
and the explicit local loopback with exact guest IRQ/SRAM/FCS.
ARMv7/QEMU and native C fixtures repeat identical counts; no wire traffic.

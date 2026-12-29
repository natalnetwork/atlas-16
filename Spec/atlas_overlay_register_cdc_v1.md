# M10-ROMBANK7: independent-clock relative ATB1 access transport

Logical candidate only. No absolute address, generated Qsys binding,
device-file backend, actual board reset wiring or physical timing
qualification. Existing flat profiles remain unchanged.

## Interfaces and invariant

One 44-bit access envelope crosses from HPS-side clock to Atlas clock:
relative word address 6, read/write 2, byte enables 4, write data 32.
A 32-bit response comes back. Reuse the previously tested bundled-data
single-transaction mailbox `atlas_ne2000_cdc_mailbox`. The crossing
is below ATB1, not a second typed ATO1 protocol. ATB1 and ATO1 remain
in the same device clock, with the same effective trusted lease.
No guest-controlled lease grant, no direct instruction-memory access.

The host Avalon-like master must hold its bus access until
`h_avs_waitrequest=0` on a host rising edge. Read data is valid on
that completion edge, not earlier. No pipelining, bursts, or posted
write semantics. Pure reads canonicalize unused write data to zero;
invalid byte enables and dual read/write strobes are deliberately
preserved so actual ATB1 rejects them. A target access is issued once
and held stable until the target rising edge with waitrequest low.
Capture the target read data at that edge; a write returns zero.
Serial request/reply handshakes preserve ordering across both clocks.

A misbehaving master that withdraws or changes an in-flight bus access
latches `h_protocol_fault`. No response can complete under replacement
payload. The synchronized fault revokes the target lease; any already
accepted device-side effect before fault recognition is real, not
retrospectively rolled back. Coordinated reset is required to recover.
A host that stops without reset/fault is not an implemented watchdog
case; an external trusted service monitor is separate.

## Reset and fresh trusted lease

The common `reset` input is explicitly a coordinated transport reset,
not a bus-controlled bit, and must abort the external host master's
outstanding access as well. A held request from before reset never
replays: the local host release chain must come up, then one host
idle observation is required before arming. Both mailbox directions
flush their launch/capture state. The device does not accept a stale
raw armed register if the host clock was stopped throughout reset;
it synchronizes only the locally reset-qualified host armed/fault
levels. A stopped clock on either side cannot complete a transaction.

Device-clock synchronous `lease_request` comes from a distinct trusted
supervisor. After coordinated reset, the device must sample it low
before a fresh high can grant. Once a granted request is withdrawn,
or a synchronized host protocol fault occurs, the lease is spent
until a new coordinated reset; a stale high grant cannot rearm it.
The effective lease is gated by this session readiness, external
request and the transport reset. Feed the exact same effective lease
to ATB1 and ATO1. Lease loss holds/revokes the instruction image in
ATO1, increments its volatile epoch, and clears ATB1 staged request
and ACK identity. A fresh transport with lease low may read current
capability/status, while ATB1 discards writes. This permits explicit
post-revoke verification without reopening a grant. A cold FPGA
reset still requires an external fresh lifetime; reset release is
not proof that upstream software DMA traffic has drained.

## Physical qualification still required

The test model's two clocks are intentionally unrelated. Their
periods are not DE10-Nano clock specifications. The existing mailbox
uses bundled data with launch stable while the toggle crosses two
synchronizer stages plus capture edge. Before fit, resolve actual
register endpoint names and constrain the launch/capture bus
max delay/skew in both directions. Constrain recovery/removal of
reset release chains, review control synchronizers individually
and do not globally false-path data buses. Check asynchronous
assertion pulse width, fanout, recovery, metastability, reset
ancestry and all TimeQuest reports. Verify actual generated Avalon
bridge waitrequest behavior and byte addressing conversion, and
that every physical HPS reset/loss closes the externally trusted
grant and flushes upstream outstanding transactions. Only then
create a separate opt-in Quartus project and independent acceptance
package. No assumed physical address or direct /dev/mem access.

The default full/wide/native project generators explicitly exclude
the candidate and the existing logical ATO1/ATB1/SHA modules. The
new transport reuses the already excluded NE2000 CDC mailbox.

## Logical test evidence

`Tools/test_atlas_overlay_register_cdc.py` constructs the independent
little-endian 32768-word image (SHA256
41d961672c369507bed5c3db35ad6f455cc4c8dd3ad4919c17cb578d80f87e76)
and builds the testbench with actual ATB1, ATO1, SHA-256 core, overlay
store and CDC mailbox. Two unrelated clock ratios (host half-period
7 ns / device 11 ns and host 13 ns / device 5 ns) use an intentional
wait cycle at each device transfer. These are simulation settings,
not clock constraints for DE10-Nano.

| Host/device half periods | Checks | Typed replies | Host reads | Host writes | Target reads/writes | Stalled cycles | Device clocks |
|---|---:|---:|---:|---:|---|---:|---:|
| 7/11 ns | 7238286 | 131079 | 1063029 | 2097300 | 1063029/2097300 | 3160328 | 28443357 |
| 13/5 ns | 7221903 | 131079 | 1054828 | 2097300 | 1054828/2097300 | 3152128 | 61466911 |

Each verifies two complete pinned one-page writes/readbacks and
real SHA comparison, matching RUN ACK releases only the first image,
and loss coincident with matching destination ACK prevents RUN on
the second. Exact one target transfer per completed access across a
whole pinned image; contiguous reads, partial reads/writes, dual
strobes, local error recovery, stale held strobe, wrong ACK, stable
bundled data across waitrequest, changed master payload, fresh
lease rearm, and status read while held after reset. A stopped
host clock during the entire reset exposed stale raw armed state
in RED; synchronizing locally reset-qualified levels fixed it.
Both final clock ratios pass. Reverse-clock test initial periodic
stall stimulus resonated with access phase; corrected to deterministic
wait for every target access; all checks then passed. Standalone
Verilator lint clean. Default full, wide, native project inventory
and SDC fixture tests unchanged; still no physical fit or STA.

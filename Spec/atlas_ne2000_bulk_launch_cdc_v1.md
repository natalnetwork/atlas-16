# M6n2d14c — optional accepted launch/terminal mailbox

A separate one-outstanding launch transaction crosses the host and
NIC clocks independently of staging admission. It carries the
complete lifetime/lease/session/frame/length and an exact echoed
reply, not an ordinary guest operation or physical MMIO address.
The host checks its current authority and separate response reader.
The receiver checks its own local coherent authority and offers
exact frame/length to the existing actual local launch gate. The
staging stop proof remains mandatory at that gate.

Status 2 means no actual launch handshake; status 0 means actual
accepted scheduler launch and observed exact terminal, including
its original local_error/code/transport (a local preflight error
is not wire acceptance). Status 3 means actual scheduler accepted
but destination authority disappeared or exact terminal was lost;
no invented NIC result. The bridge takes the actual terminal ACK
only for the same retained identity/frame. An already observed
actual terminal remains historical evidence even if authority is
lost before mailbox reply; it is never rewritten into a different
result. A malformed terminal is not ACKed, sticky local fault
requires supervisor revoke/drain. Source authority loss sticky
quarantines old grant, old raw response drains privately; no
automatic retry. Echo mismatch is sticky protocol fault requiring
coordinated recovery. The control mailbox is distinct from stage
stop, so source admission follows the actual session lifecycle
in later integration. No physical endpoints, no NIC reset or
actual packet replay caused by transport reset.

## Interface and logical evidence

267-bit request = {lifetime[64], lease[64], session[64], frame[64],
length[11]}. 276-bit response = {same exact echo[267], status[2],
local_error[1], code[4], transport[2]}. Distinct source and reader
identity. The destination consumes the offer exactly once on real
launch-ready or explicit no-accept denial. Only an actual accepted
launch enters WAIT_TERMINAL. Exact current owner/frame terminal is
consumed on the destination edge; real response is held by mailbox
until exact reader or private discard after source loss. Genuine
terminal already received on that edge remains its original
historical verdict even on later destination revoke. Status 3
reports lost observation, cannot retract accepted writer. A
mismatched terminal frame is never ACKed; local d_fault sticky,
real owner remains for separate local fence/drain. No automatic
replay. Actual core reset remains independent; future integration
must combine transport and actual owner drain, and independent
peer proof before opening a fresh session.

Test connected to the actual protected stage CDC frontend, not a
controlled-peer mock. Six independent half-clock ratios 5:7,
7:5,3:19,17:3,5:5,11:13: 1,040,733 checks, 36 complete 16 KiB
guest SRAM scans, 10,884 actual accepted RX bytes, 42 accepted
scheduler launches, 36 true COMMIT, 24 actual terminal ACK and
54 visible host replies. Max 1514-byte FCS/wrap and 60-byte real
packets, exact high source/destination/reader tags, wrong stage
stop returns no accept, actual local preflight failure distinct
from NIC acceptance, same old grant quarantine, genuine result
held across later remote loss, source revoke during actual write,
destination revoke before terminal status 3, destructive transport
reset not connected to actual NIC, fresh no replay. Normal control
stop closes new admission without dropping historical held result.

Corrupted actual terminal frame fixture 49,272 checks (no false
terminal ACK; actual PRX still visible, local fault requires actual
revoke/drain); corrupt actual response echo fixture 49,878 checks,
no false host result and sticky fault. 21 functional mutants,
three structural raw-crossing mutants rejected. Generic isolated
lane 1,659 FF bits, exact 267/276 bundled D/Q, four two-flop
controls and four reset-release chains, no other raw crossing,
RAM/latch/SCC/undriven nets. Physical delay/skew/MTBF/Quartus and
actual control lifecycle integration/production authority remain
separate. No physical register/HPS/ETH0 access.

# M6n2d14b — actual NIC behind protected staging CDC

Bind the protected pre-effect stage lane to the existing optional
actual combined RX/TX word frontend. Upload commands and replies
cross h_clk/clk; local NIC launch, terminal, TX word service and
supervisor remain in clk, no external register access. Use existing
run/ack four-phase stop protocol pattern: local stop closes host
admission, acknowledgment stays high until all accepted host
requests/replies discharge, then synchronized destination stopped
proof plus destination mailbox drain permits launch. A local
destination drain alone never proves host stopped. Actual new
session also waits for stop proof, real NIC drain and newly
withdrawn/reasserted peer proof; held old open not silently rearmed.

Transport reset is coordinated for the mailbox/control only; it
immediately fences actual session and pre-effect stage but does not
reset the actual NIC. Accepted RX writer and actual TX owner must
drain, using explicit supervisor cancellation as appropriate.
Stop is not session revoke. Trusted coherent authority in two
clock domains is an explicit prerequisite, production role binding
and physical CDC constraints remain separate. No default profile
changes.

## Interface and stop proof

The optional actual frontend has two independent clock inputs. The
315/302 stage mailbox and its authority tags are the only ordinary
host transport; launch/terminal/TX/guest/supervisor remain local.
A rising run request is synchronized to host, which acknowledges
opening its gate. Normal stop withdraws run only after START saw
the rising acknowledgment; the falling acknowledgment requires
actual host drain even if the destination mailbox is already empty.
A separate registered host idle proof covers startup's asymmetric
reset release. STOPPED requires synchronized idle proof, local
state and destination drain. It is not a reset of actual NIC.
At the host drain edge capture the stable 193-bit bundle
{healthy, lifetime, lease, session}, then capture in destination
after the synchronized falling acknowledgement. The enabled
destination register is independently mapped one-to-one. The
local launch port is admitted only during a proved stop with
the complete recorded healthy identity matching current local
trusted authority; later unrelated live host changes do not
rewrite that snapshot. Supervisor must still propagate revocation
to the destination: this historical stop proof is not instantaneous
remote-current authority. No launch when reset-only stopped proof
lacks a valid prior run-stop bundle.

On transport_reset the common mailbox/control reset clears only
the pre-effect path; the actual NIC sees ingress fence, never
reset. Fresh local open waits for real drain, stopped transport
and freshly withdrawn/reasserted peer proof. The actual held TX
owner requires exact local admin abort or true completion; an RX
writer which accepted commit retains its own ownership. Both
ordinary launch and TX terminal remain local and unexposed across
this stage lane. The testbench supplies independently clocked
trusted identity provision; no claim of production authority source.

## Verified evidence

- Six clock ratios 5:7, 7:5, 3:19, 17:3, 5:5, 11:13: 742,038
  actual checks, 24 full 16 KiB guest SRAM scans, 9,840 bytes
  accepted by actual RX guard, 18 actual COMMIT/12 ACK. Full
  1514-byte packet/FCS/ring wrap, exact 60-byte RX, actual six-byte
  precommit transport loss no PRX, actual postcommit writer remains
  owned while old TX retains ticket; explicit admin abort; PRX and
  TXE independent, fresh actual session no replay.
- Held seal response with stopped source clock prevents local
  launch though remote mailbox empty; stop during START does not
  reuse stale low ack. Each full high grant field mismatch, later
  live host change, unhealthy and quarantined stop proof, stale
  peer proof, actual owner drain. Startup asymmetry at clock ratio
  7:5 discovered and fixed by independent registered idle evidence.
- 13 deliberate functional faults and four structural defects
  rejected. Generic flattened actual composition 4,441 FF bits,
  315/302/193 exact bundle launch/capture bits (810 total),
  seven two-stage control chains and six reset-release names,
  all underlying memory shapes unchanged, no SCC/latch/undriven
  or other raw domain dependency. Independent enabled register
  made exact stop-bundle data proof explicit.
- REVIEW ONLY candidate Tcl: exact endpoint and clock preflight,
  seven first-stage scalar cuts, three full bundle max/min/skew
  constraints with receiver-clock candidate budgets. Mock good
  case periods 13/20 ns and nine fail-closed missing/wrong/
  duplicate/clock cases. No TimeQuest execution, routed delay/skew,
  recovery/removal, MTBF, physical HPS or ETH0 claim.

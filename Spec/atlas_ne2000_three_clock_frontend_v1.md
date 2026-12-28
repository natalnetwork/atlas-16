# M6n2d6c2 – actual three-clock supervised NE2000

Optional `atlas_ne2000_three_clock_frontend` combines the actual
supervised NIC and the independently tested admin CDC. No direct
admin bypass, physical HPS address or actual Ethernet driver.

```mermaid
flowchart LR
 A["Trusted supervisor service<br/>a_clk"] <--> AM["Admin mailbox<br/>195 / 397 bits"]
 AM <--> S["Supervisor / admission<br/>clk"]
 S --> F["Ordinary CDC + actual NIC<br/>clk"]
 F --> S
 H["Ordinary packet service<br/>h_clk"] <--> OM["Ordinary mailbox<br/>183 / 186 bits"]
 OM <--> F
 G["Guest bus<br/>clk"] <--> F
 P["Independent trusted loss + peer proof<br/>clk"] --> S
```

Administrative command and reply are exclusively `a_clk`.
Ordinary host request/reply and `h_drained` exclusively
`h_clk`. Guest ports, host fault, loss and peer-reset proof
are NIC-clock `clk`. `a_drained` concerns only the admin source
slot, not normal packet or NIC drain. Raw live epoch and
exhausted are kept inside the composition. Discover epoch
with the read-only zero-ID/zero-epoch STATUS yielding a keyed
STALE response; no asynchronous wide status bus. The admin
service must retain increasing IDs for the coordinated lifetime.

The admin mailbox uses only coordinated system reset. Hold
that reset across NIC, ordinary and admin clock edges during
initial startup; both mailbox reset releases are local and
require local clocks. While ordinary loss occurs, the actual
NIC supervisor immediately revokes packet admission, preserves
ticket and command identity, and generates the normal
ordinary reset only. The admin CDC blocks both request
handshakes during local loss and until the mandatory post-loss
low-valid edge. Already accepted administrative reply must
remain transferable even during loss, independently from the
ordinary mailbox. Admin-only restart/reset and provisioning
the durable trusted ID source are not implemented.

## Actual packet/administration tests

The original actual NIC fixture drives guest I/O to configure
packet SRAM, receives an actual frame with FCS, transmits
1,514 immutable bytes while overwriting guest SRAM, and reads
back the full 16 KiB packet RAM. Administrative command
driver learns epoch only from returned snapshot, uses full
keys and distinct IDs. The testbench observes internal wires
only for assertions, not to drive privileged request ports.

- Normal STOP/REVOKE waits for packet owner's actual drain
  and ordinary host response retirement; a halted ordinary
  clock cannot falsely acknowledge. Normal RUN can resume
  an incomplete logical owner. Admin STATUS and STOP progress
  independently of a held ordinary reply.
- Hold an admin response and halt its clock while a distinct
  ordinary operation completes. Verify the full admin snapshot
  is unchanged; retire upon admin clock resume.
- Actual real TX ticket 3 survives loss after consuming a
  byte-view release with ordinary reply held. At the same
  time, old admin STATUS snapshot survives a halted admin clock
  and ordinary reset, without changing its old key/epoch.
- Queue ABORT with old epoch while loss is held. Command remains
  in admin mailbox, is not offered to supervisor until
  rearm edge, then actual keyed STALE response; ticket not
  altered. Separate loss starts after actual STATUS acceptance
  but before admin response capture; result still crosses.
- Epoch discovery verifies newly advanced epoch. Stale proof,
  wrong full-width ticket, wrong session and premature reopen
  refused. Fresh external proof plus exact ticket abort clears
  retained real ownership; OPEN then installs greater session.
- Explicit ordinary RESET reply survives ordinary reset.
  Coordinated system reset masks both slots and resets lifetime;
  new zero-ID epoch observation verifies epoch 1.

The actual loss/proof source must be trusted NIC-clock signals;
this interface does not assert that an HPS reboot actually
occurred. The administrative channel is not exposed as a guest
opcode. Next re-inventory exact crossings for this hierarchy
(961 payload bits across both mailbox pairs and ten
single-bit control chains; verify actual root reset paths).
Prior ordinary-only timing candidate is not valid for the
new hierarchy without review. Target clocks, reset timing,
synchronizer placement, bundled-data delays/skew, physical
MTBF and actual HPS bridge/ETH0 remain outside this offline
profile.

## Offline acceptance

`python Tools/test_ne2000_three_clock_frontend.py --mutations --yosys yosys`
on Icarus 12.0 / Yosys 0.23: 126,863 functional comparisons,
24,987 ordinary operations, 41 actual administrative
operations (41 destination takes and 41 replies), 1,585 keyed
ordinary verdicts, 1,514 TX bytes, one RX/FCS frame and full
16 KiB guest SRAM scan. Extra 306,119 privileged wire
correspondence samples. Six deliberate wrapper errors
rejected: wrong admin clock, missing local loss fence,
ordinary loss resetting admin mailbox, missing NIC loss,
wrong admin argument and disconnected reply ticket.
Generic synthesis: 961 ordered bundled data bits in two bank
pairs per mailbox, ten exact two-stage control synchronizer
chains with sole first-stage fanout; four synchronous packet
memories unchanged, zero undriven nets, latches or SCCs.
This is not measured physical frequency or timing margin.

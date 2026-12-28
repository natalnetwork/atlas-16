# M6n2d6b – actual supervised dual-clock NE2000 profile

The optional `atlas_ne2000_supervised_frontend` composes the
validated ordinary CDC frontend and NIC-clock supervisor. It
has **no direct external OPEN, ABORT, STOP, REVOKE or RESET pin**
accessible to the ordinary envelope. The administrative port is
separate, NIC-clock synchronous, trusted and must not be wired
to a guest I/O address or exposed to an untrusted host process.

```mermaid
flowchart LR
  A["Trusted admin command/reply<br/>NIC clock"] <--> S["Supervisor<br/>epoch / ID / held reply"]
  P["Independent peer reset proof<br/>and loss indication"] --> S
  S -->|"stop, registered revoke/reset,<br/>qualified proof, open, abort"| F["Actual ordinary CDC frontend"]
  F -->|"actual stopped/drained, active,<br/>ticket, ready, accepted"| S
  H["Ordinary host<br/>host clock"] <--> F
  F <--> N["NE2000 NIC + packet SRAM"]
  G["Guest I/O<br/>NIC clock"] <--> N
```

All `admin_*`, `loss`, `peer_reset_confirmed`, guest ports and
`host_fault` belong to `clk`. Ordinary `h_req_*`, `h_rsp_*`
and `h_drained` belong to `h_clk`. `admin_live_epoch` and
`admin_exhausted` are local synchronous observations; they must
not be sampled asynchronously by HPS. The command and immutable
response use the exact v1 administrative contract in
`atlas_ne2000_supervisor_v1.md`. Actual NIC predicates are returned
without prediction: stopped (ordinary four-phase round trip),
aggregate drained (including actual logical owners),
active/session, pending/ticket, open/abort ready and accepted.

Only coordinated `rst` resets the supervisor and its reply slot.
Ordinary `transport_reset` resets its own CDC mailbox and
revokes the NIC, but not administrative state or retained TX
ticket. In the active clock domain, an external loss is a trusted
level held across at least one edge; transport reset and stop
immediately fence the ordinary channel. The registered normal
revoke and reset pulses avoid a combinational loop through the
feedback from actual NIC. These are local RTL signals, not
proof of a real peer reset or an authenticated external channel.

## Tested sequences

- Initial fresh OPEN and explicit RUN. Stop while a held ordinary
  rejection retains a response: status/stop can progress but REVOKE
  is refused until the host consumes the reply and the two-clock
  round trip plus aggregate drain complete. A halted host clock
  cannot be treated as acknowledgment. Normal revoke after drain
  advances admin epoch; stale proof and stale NIC session ID are
  independently refused.
- Guest configures packet memory, receives an actual 60-byte RX
  frame plus FCS, transmits 1,514 immutable bytes despite guest
  memory overwrite, and verifies the full 16 KiB guest SRAM.
- Guest creates real pending TX ticket 3. Actual byte-view release
  accepted; ordinary response deliberately lost by trusted loss.
  Held administrative STATUS still returns its old keyed snapshot
  (epoch, active session and ticket) while the **live** epoch advanced.
  No automatic retry. Wrong admin epoch, stale peer reset evidence,
  opening against a pending ticket and wrong full-width ticket
  are refused. After fresh independent proof, exact ticket abort
  retires the real owner. Then OPEN admits a greater NIC session.
- Explicit RESET revokes in-flight ordinary command; fresh proof
  required again. Rapid start/stop with host clock disabled cannot
  prove stopped until clock returns. A stopped transport with
  unfinished logical BEGIN does not prove aggregate drain; RUN can
  resume it and finish/cancel the staged operation, whereas REVOKE
  is refused. Coordinated system reset invalidates both slots.
- Returned snapshots are pre-command state, not a live assertion.
  Testbench observes internal status wires solely to verify actual
  binding; the public module does not offer bypass control inputs.

This remains an offline optional composition. A separate admin
CDC transport, not cleared by ordinary reset, must carry all
command and reply fields and deliver trustworthy loss/peer-reset
evidence. Prior CDC timing inventory/candidate Tcl was for the
ordinary frontend hierarchy; re-inventory the composed target,
and qualify actual clock/constraint/reset, board fit and ETH0
before physical use. No HPS MMIO, real peer reset source,
physical network or board programming is introduced here.

## Offline results

Run `python Tools/test_ne2000_supervised_frontend.py --mutations --yosys yosys`.
Icarus 12.0 / Yosys 0.23: 126,783 behavioral comparisons,
24,986 ordinary operations, 34 administrative operations,
1,585 keyed ordinary verdicts, 1,514 immutable TX bytes,
one RX frame with FCS and one full 16 KiB SRAM scan; 305,833
additional privileged wire correspondence samples. Eight
deliberate binding defects rejected (six by correspondence
checks and two by behavioral loss masking):
loss clearing admin, wrong drain source, unqualified proof,
fabricated OPEN/ABORT acceptance, missing ordinary reset,
missing revoke, changed ticket. Generic synthesis
reports no undriven nets, SCCs or latches; exact two control
synchronizers and four packet memories remain intact. The
existing Icarus rx_plan constant-select sensitivity warning
is unchanged. Isolated supervisor regression also rerun:
344 checks, fourteen deliberate contract defects rejected.
No physical throughput or metastability measurement.

# M6n2d5b – actual NE2000 ordinary envelope across independent clocks

This optional RTL profile joins the proven one-slot CDC mailbox
to the actual five-lane envelope/NIC. It does not itself provide
a physical HPS-side bus, an Ethernet service or an electrical reset
handler. The guest CPU ports and trusted administrative inputs
and outputs (including host_fault, active_session, nic_drained,
host_pending/ticket/abort) belong exclusively to the NIC clock
`clk`. Ordinary h_req/h_rsp and h_drained belong to `h_clk`.
No asynchronous sampling of NIC administrative buses is authorized.

## Packed fields

MSB to LSB, no truncation/padding or implicit conversion:

| Direction | Bits | Field |
|---|---:|---|
| Request | 182:180 | lane |
| | 179:116 | session |
| | 115:52 | token |
| | 51:48 | op |
| | 47:32 | index |
| | 31:0 | data |
| Reply | 185:183 | lane |
| | 182:119 | session |
| | 118:55 | token |
| | 54:51 | op |
| | 50:35 | index |
| | 34 | accepted |
| | 33:2 | data |
| | 1:0 | result |

```mermaid
flowchart LR
  H["Host clock: request and reply"] <--> MBA["183/186-bit mailbox<br/>one outstanding slot"]
  MBA <--> E["NIC clock: envelope<br/>five lanes"]
  E <--> NIC["Actual NE2000<br/>packet SRAM and guest IRQ"]
  S["Trusted NIC-domain supervisor"] -->|run| A["Host two-flop synchronizer"]
  A -->|admission gate| MBA
  MBA -->|host slot drained| B["Host run/drain ACK"]
  A --> B
  B -->|ACK through two flops| S
  NIC -->|NIC + envelope drain| S
  MBA -->|destination drain| S
  S -->|fresh peer proof and stopped drain| E
```

## Normal stop and fresh opening

1. At reset, the transport is stopped and the NIC session inactive.
   An initial or subsequent new open must be made with stop held
   high. Wait for stopped AND nic_drained (aggregate drained);
   the supervisor must also establish peer reset confirmation.
2. After every coordinated system reset, quiesce or transport
   loss, the previously asserted peer_reset_confirmed is obsolete.
   With revoke released, observe it low on a NIC clock edge, then
   raise it only when the independent peer is actually reset and
   cannot issue old operations. The transition is enforced by RTL;
   the physical meaning of confirmation remains the supervisor's
   responsibility. Offer a new greater 64-bit session ID only
   after old open_valid is withdrawn. The underlying guard still
   decides freshness and the actual accepted-open edge installs
   the envelope epoch. No ordinary message can open a session.
3. Release stop only after opening. The NIC-domain control state
   moves STOPPED -> START, drives a run level through two
   host-clock synchronizer stages and waits for the synchronized
   rising acknowledgment before considering RUNNING. Host
   admits no transaction until it observes run.
4. Assert stop for a *normal* stop. Once RUNNING, run is withdrawn.
   If stop is asserted during START, START must still await the
   rising acknowledgment before withdrawing run; a stale ACK=0
   cannot prove completion of a run that has not yet propagated.
   The host may admit a final transaction before it observes the
   withdrawal. Stop is not asynchronous revoke; that transaction
   must finish. Host ACK stays high until the synchronized run
   is low **and** the host mailbox is idle (including acceptance
   of its final reply).
5. STOP_WAIT observes the synchronized falling ACK before
   returning to STOPPED. The separate destination mailbox
   d_drained must also be true before producing stopped. Only
   stopped AND nic_drained produce aggregate drained; NIC drain
   includes all actual lanes, pending packet ownership and the
   envelope. A partially transmitted command or retained view
   may prevent NIC drain even after the ordinary transport stops.
   Finish such logical work before normal stop, or explicitly
   revoke and perform the documented loss recovery. Keep stop
   asserted while relying on stopped; releasing it may start
   a new run at the next NIC edge. No new open is possible unless
   stop is still asserted and aggregate drain and fresh peer
   confirmation are true.
6. Neither d_drained alone nor nic_drained alone implies the
   host saw a verdict. A stopped host clock can prevent drain
   indefinitely; no timeout is silently treated as success.

## Abrupt loss (not a normal stop)

A trusted NIC-domain quiesce revokes actual NIC session at once,
but a CDC transaction might still be in flight or retain a reply.
Its downstream valid/ready can be masked before it finishes.
The supervisor must use the explicit coordinated transport_reset
if continuing is unsafe or impossible. Assert transport_reset
across at least one NIC rising edge (the synchronous NIC revoke
must execute) with stop asserted for recovery. It asynchronously
masks ordinary mailbox valid/ready and resets both domains'
transport release chains; the local NIC administration is
quiesced, but the real NIC, SRAM and its pending TX-owner state
are **not** reset by transport_reset. The synchronous controller
and mailbox release independently with each clock. The host
must invalidate its old outstanding transaction and not retry it
automatically. Even when a response was accepted downstream,
reset cannot undo real packet consumption.

After transport_reset, keep stop high, require exact trusted
abort if the real NIC has retained a TX ticket, and wait for
aggregate drained. Require new peer-reset confirmation and
a greater session ID as in the normal opening protocol. Old
held open_valid must not rearm, even with fresh proof.
The separate full system rst resets the NIC itself, including
its high-water lifetime; any session freshness across system
power loss remains a higher-level provisioning requirement.

No live network transmission, guest MMIO mapping, HPS address,
real interrupt routing, hardware reset control or physical CDC
qualification is established by this RTL. Add target-specific
bundled-data max-delay/skew constraints and synchronizer
recognition, clock/reset recovery timing review, physical
transport adapter and trusted supervisor before board use.

## Offline RTL and generic synthesis evidence

Run `python3 Tools/test_ne2000_host_cdc_frontend.py --mutations
--yosys yosys`. Icarus 12.0 and Yosys 0.23 produced 126,674
assertions, 24,984 complete ordinary operations, 1,585 keyed
verdicts, 1,514 immutable TX byte comparisons, one actual RX
frame with FCS and one full 16 KiB guest packet-SRAM scan.
NIC half-period was 5 ns, host 7 ns followed by 3 ns. Both a
held host response and a paused source clock prevented false
stop proof; rapid start/stop with the source paused required
the full round trip. Actual consumed TX-byte reply was lost,
and pending exact ticket abort plus fresh peer proof remained
necessary. A stale high peer reset level and a held old open
offer were independently rejected, even after mailbox loss.
Ten functional defective variants rejected; generic
synthesis verified both supervisor synchronizer shift chains
with sole first-stage fanout, no combinational SCC/latches and
the same 2 x 8192x8 + 2 x 1514x8 synchronous packet memories.
Unchanged single-clock composition and isolated mailbox
mutation/structural suites passed again. Icarus reports its
known constant-select sensitivity warning in rx_plan; no
compile errors for the accepted variant. Neither test is an
actual data-rate, physical timing or metastability measurement.

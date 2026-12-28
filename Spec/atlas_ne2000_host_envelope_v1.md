# M6n2d4a – local transport envelope

One synchronous registered transaction slot multiplexes the five local
NE2000 word lanes (0 RX command, 1 TX command, 2 RX result view, 3 TX
descriptor view, 4 TX byte view). It adds neither physical bus allocation
nor CDC. Unlike five independent mailboxes this costs only one envelope
and ensures no operation overtakes an unobserved verdict. Throughput must
be measured before selecting the physical implementation.

The trusted accepted session-open edge installs a nonzero epoch while
inactive and drained. The data caller supplies lane, session, token,
four-bit operation, 16-bit index, 32-bit data. Operations 0–7 forward
to the selected local lane (three-bit opcode); the underlying lane
decides operation legality. Op 8 is a passive word-command result lookup
on lanes 0/1; exact full session and token must match a valid result
and code 1, 2 or 3. Other operations, invalid lane, wrong epoch and
zero token reject locally without any peer handshake. Word-result query
does not ACK, consume, or wait: absent result returns rejected, repeat is
safe while the exact result exists.

A valid/ready request captures all fields then drives only that lane's
request, immutable until peer acceptance. One response may be pending;
the selected lane response is consumed only after its request handshake.
The peer must echo full session, token and opcode. The envelope echoes
the original lane, full session/token, op and index, along with verdict,
32-bit data (only accepted view read), and 2-bit actual result code
(only successful op 8). Incorrect peer echo is a protocol fault,
returns rejected with zero data, and blocks subsequent requests even
after that response retires until revoke/reset. No response from an
unselected lane is consumed. Result query's successful observation
is distinct from the actual command result code.

On inactive epoch or reset, request, peer offers/ready and responses
mask immediately; the slot clears on the next edge. Drain means idle,
not reset; it must be composed with all real NIC/lane and external
transport drains and may not be used alone to reopen. Lost verdicts
after an accepted side effect are ambiguous; never automatically replay.
No timeout, MMIO access, live networking or physical timing claim.

## M6n2d4b binding to actual NIC

`Hardware/atlas_ne2000_host_envelope_frontend.sv` connects the complete
five-lane slot to one real shared NIC. The two lower lanes map RX/TX
word operations and exact result lookup; the three upper lanes map RX
result/TX descriptor/TX byte views. Word readback data is zero.
There are no externally exposed raw view or direct byte-ready ports.
The inherited word frontend has `ENABLE_EXTERNAL_DRAIN=0` by default;
the envelope wrapper sets it to 1 and connects the actual envelope
drain to the real session guard in addition to the previous seven
NIC/lane drains. Only actual `open_accepted` installs the epoch.
A rejected local response alone therefore owns the aggregate drain,
even while all seven underlying owners are idle. Host fault aggregates
the envelope, word lanes and existing NIC fault indications. Fault
handling still requires supervisor quiesce and, where necessary, exact
trusted abort; it does not manufacture a wire completion.

The public-interface fixture (no direct host packet side-channel)
passes 126,574 checks, 24,992 envelope operations and 1,585 actual
keyed message verdicts. It sends a real 60-byte RX frame, observes its
RX terminal view and IRQ, verifies the full ring/SRAM including FCS;
reads every byte of a real 1514-byte immutable TX snapshot after
rewriting its source, verifies separate release/completion and IRQ.
It tests exact keyed op8, rejection, passive view release, guest STOP
on the actual consuming release edge, masked revocation before
the peer edge and after a real accepted byte consume, retained old TX
ticket, keyed trusted abort, fresh peer reset proof, and coordinated
reset. Eight intentionally broken bindings are rejected. Generic
synthesis has no SCC/latches and keeps exactly two 8192x8 and two
1514x8 synchronous memories. Both existing direct profiles and
isolated envelope tests pass unchanged.

Run `python3 Tools/test_ne2000_host_envelope_frontend.py --mutations
--yosys yosys` with Icarus 12.0/Yosys 0.23. The synchronous local
operation latency is not the future shared HPS bus/CDC latency. Before
physical address allocation, decide coherent transport handshake and
external supervisor drain/error recovery; no live Ethernet or board
timing result is claimed.

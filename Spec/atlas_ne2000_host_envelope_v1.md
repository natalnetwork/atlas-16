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

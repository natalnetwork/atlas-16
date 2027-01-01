# Protected ATB2 native host loader, source-only

The earlier Python oracle verifies the actual typed ATO2/ATB2 contract.
The new C implementation uses immutable 180,224-byte little-endian input
and an independently supplied SHA-256 pin. It checks the input before
sending anything. The four-byte protocol capability and bridge marker,
stable bracketing identity, counter and digest snapshots, exact staging
mask, typed sequence, two matching replies and exact ACK are explicitly
checked. The actual returned 90,112 words are also streamed into an
independent host SHA-256. A successful COMMIT leaves the CPU held unless
the caller explicitly requests RUN. RUN is accepted only with the
confirmed post-ACK state. Failed or ambiguous operations request one
terminal revoke; no automatic retry, raw register reset, fallback or
claim that physical isolation is confirmed.

The explicit AFSM5 adapter creates its admin client from the same
authenticated exclusive KIO session. It validates input before claiming
the virgin loader, keeps the independent AFSM heartbeat alive (at least
every 128 command/poll operations or after 200 ms measured monotonic
time), and returns the original live admin handle for continued heartbeat
and independent continuity-controlled manager admission. There is no
physical path discovery or `/dev/mem`.

The complete load/run fixture issues 180,228 exact commands and ACKs;
held mode issues 180,227. Source-only PC/ARM Cortex-A9 QEMU results match
for all 25 fixture checks with ten faults, including final wrong word,
wrong digest, uncertain RUN and missing ACK; the heartbeat count itself
is elapsed-time-dependent. Actual compiled admin and KIO adapters were
also exercised under a synthetic ioctl backend, completing 180,228
commands, returning the same live lease and rejecting three terminal
fault cases. UBSan host tests and dynamic Cortex-A9 cross build passed.
These are C/fixture results, not a C-to-real-RTL full-loop simulation
or a physical HPS test.

A full RUN uses about 6.67 million reads and 3.06 million writes in the
current conservative protocol, before the AFSM heartbeat I/O. Real
latency is still unknown. Measure on the qualified HPS before considering
a kernel-side batching optimization; do not remove identity, echo,
digest or revoke invariants to gain speed. The AFSM hardware watchdog
remains independent even if a callback never returns.

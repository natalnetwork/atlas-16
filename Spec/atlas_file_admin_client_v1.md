# AFSM privileged relative client

A serialized HPS supervisor consumes the *real opaque* managed C owner
plan, not arbitrary supplied boot/lease parameters. Its callbacks are
ordered full-width relative operations supplied by a future exclusive
protected driver. This is not a Linux MMIO driver, and never opens
/dev/mem or maps any address. A separate emergency callback requests
withdrawal through the owning driver; it conveys no proof of drain and
must not be treated as permission to eject. The independent FPGA
watchdog expires if the client stops heartbeats.

Open requires identity/version, sequence 1, initial result and last
sequence, actual held core, no requested or live authority, no pending
or fault. Every operation observes the next sequence; exactly one
command is written; actual result and consumed sequence must match.
Denial consumes the sequence but is not retried. Any wrong readback,
failed callback or timeout fences the client, invokes emergency once,
and prohibits subsequent writes. No hidden retries, reconnect or reset.
A normal owner publication checks both drains and native inactivity,
views actual opaque plan, stages all five words, rechecks plan before
command, then independently reads actual owner fields and status again.
Owner observation alone is NOT native grant, journal recovery, exact
volume witness or safe removal. After publication the service still
must separately activate and check both raw live witnesses and the
guarded receipt. Normal STOP checks actual withdrawal; only owner and
manager STOP may await both native drains with CPU still running.
STOP_ALL holds the CPU and invalidates the client; it is not an eject.

Tests: actual AFSM hardware via streamed relative bus test harness;
create real managed proposal from C service on disposable regular-image
journal and native CPU simulation. Test protocol and loss, including
one ambiguous command write after the actual bus accepted it, no retry.
The actual root driver, generated Qsys and physical HPS remain separate.

# DOS2as — Privileged typed AFSM client and native file-service test

The C AFSM client consumes the actual opaque managed owner proposal
from DOS2aq. It has no public raw owner-publish API. The relative IO
callbacks must be supplied by a future exclusive protected HPS
driver; it opens no device file, performs no physical MMIO or mount,
and has no absolute address. A driver emergency callback requests
withdrawal exactly once when communication becomes ambiguous; this
is not a successful unmount or verified drain. The independent
hardware heartbeat limits the duration of a lost session.

The client checks the initial AFSM capability, sequence, status and
held core. It requires the actual loader lease, verified native RUN
and both independent stopped/drained file ports before requesting the
manager. Each typed command consumes one sequence; the client reads
back exact next and last sequence, result and live status, never
reissues an ambiguous command. A missing command acknowledgement
may mean the hardware already accepted it. The client fences itself
and stops sending heartbeats instead of issuing a replacement.

Owner publication checks the actual managed plan before and after
staging its five words. It reads the **actual independently
latched board owner fields twice** with sequence and status checks.
It does not activate the service; the original C journal/volume and
both live callback checks still run upon the subsequent activation.
Stop owner/manager waits for actual withdrawal and both independent
native port drains. Stop all holds the CPU and closes the client;
it is not a safe-removal indication.

## Evidence

- Actual C module compiled with strict warnings and ARM GCC 14.2
  for Cortex-A9 hard-float EABI5 (relocatable object, not board execution).
- C client tests use real AFSM RTL, real existing board authority
  and real conduit with simulated loader/store readiness. Confirmed
  clean typed loader/manager and stop, each missing drain, invalid
  plan and bad identity, lost accepted command response, sequence
  mismatch, expiry; eight separately compiling defective C clients
  rejected. No repeated command write after ambiguous acceptance.
- A real opaque plan from the actual managed native C service and
  durable disposable journal is accepted into actual AFSM RTL,
  exact board owner read back, stopped and canceled.
- An end-to-end logical **two-simulator** test connects real AFSM RTL
  readback to the real pinned Hack+ CPU/AFSB/AFGE simulation. The CPU
  fixture is fed only the independently observed AFSM owner, and both
  raw live callbacks check the actual AFSM through the C client and
  the existing exact test volume receipt. This is not a physical
  fabric or genuine HPS device driver.
  Native SAVE of 515 bytes succeeds in five exact protocol request/
  reply pairs, checks resulting image and retained prior, and
  retires exactly 1,013,783 instructions (same prior baseline), with
  1,029,719 native RTL witness checks and 262 independent AFSM live
  observations. Explicit withdrawal occurs after verified native
  drain. No new guest ROM instructions or register aperture.
- The usual ARM driver and actual generated Qsys qualification,
  device permissions/exclusive transport, real vfat files/USB
  mount and safe-removal, physical board programming and test are
  **still open**.

Run the new client regression with
`python Tools/test_atlas_file_admin_client.py --iverilog-root ... --font ...`
and native file regression with
`python Tools/test_atlas_atx3_file_stream.py --managed-service --admin-client --case two-chunks --iverilog-root ... --font ...`.

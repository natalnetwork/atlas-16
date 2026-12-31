# DOS2p — protected native pending continuation (private candidate)

## Boundary

The opt-in `file_async_candidate=True` linker input operates only on the exact
DOS2l reflected-CRC ROM predecessor. No standard ROM, public syscall, application
scheduler, HPS mount, actual storage driver, or deployed FPGA image is changed.
The candidate retains the DOS2o AFSB transport and the existing protected
single-owner file write gate. The fixture executes real retired Hack+ instructions,
real timer ISR and C service; Linux regular-file images are the backend, not
physical target media.

## State protocol

| Phase | Gate/owner | Caller selector | Result |
|---|---|---|---|
| Enter | existing exclusive ticket, event 12 | save original, select bank 5 | private |
| Submit | ticket and protected frame retained | bank 5 | private |
| Yield | gate busy 6, event 12 verified | restore and read back saved page | 4 PENDING |
| Resume | result marker, gate, event, armed state, saved page, owner and phase checked | fixed common continuation, then bank 5 | clear PENDING |
| Finish | existing reply/CRC/receipt checks | existing restoration | existing result |
| Failure | existing cancellation and scrubbing, no new operation | existing restoration or trap | existing failure |

PENDING has exactly one fixed continuation. It is not a caller-provided
address; the current fixture explicitly resumes it, and does not pretend that
a general task dispatcher already exists. The test stops at the common pending
self-loop and permits the timer ISR to retire before resume. The exclusive
request and all private buffer ownership remain bound throughout. Wrong marker,
caller selector or owner traps before additional guest writes.

The common ISR increments RAM 21 (low) and 22 (high). The candidate reads
high-low-high and allows at most four attempts for a consistent sample. Exact
IRQ_CTRL and TMR_CTRL enable settings and 49,999 reload are mandatory; the
existing 50 MHz model is one millisecond/tick. The 5,000-tick deadline is
checked on resume, not the number of cycles spent stalled on HPS. Unsigned
low-word ordering determines when a carry is expected; the high-word delta must
agree, including 32-bit wrap. Backwards time and unexpected high jumps fail.
A positive 32,767-resume budget remains independently bounded even if ticks
do not advance. Before-submit disabled timer is rejected without transport.
After-submit timer loss, expiration and invalid clock are cancellation/failure,
not permission to retry the write. A completed host COMMIT without guest receipt
is resolved via independently verified journal generation recovery.

## Measured candidate

ROM SHA-256:
`4af06c652bdabb372946a4a555b18fbe2c3002f7e4ae3023ebe2ebd0002c25d3`.
Common 24,517/24,576 words; page 5 2,799/8,192 words.
Eleven actual CPU/AFSB/C groups, six normal full request/reply pairs exactly
matching prior wire SHA and final image SHA. Full 512-byte chunk requires
27,331 build retires, 65 retires to publish PENDING, 38,034 total active
retirements (including resume), versus 37,470 old paused and 38,190 old normal
live busy polling. These counts are not elapsed disk speed. A 1,500-tick
delay across 32-bit rollover succeeds once, and 5,000 ticks after actual C
COMMIT fails safely and recovers generation 1 independently. See JSON for
individual cases, hashes, budget and raw counts. No arbitrary user code is
scheduled during waiting in these tests.

## Next acceptance

Integrate the fixed continuation with a protected real OS dispatcher and a
public syscall only after application buffer lifetime, caller/owner restoration,
completion/error receipts, and timer ownership are independently established.
Then deploy trusted target HPS boot/mount and actual fresh-remount CRUD,
read/write/eject and USB/FAT32. Physical FPGA timing and media durability remain
open. Do not select this private candidate for a field release.

Seven compiling omissions rejected by actual CPU tests: pending marker, caller
selector, disabled timer guard, deadline, high-word timing guard, negative
budget guard and owner recheck. Legacy supervisor linked CPU and DOS2o live
normal CPU suites independently pass with identical hashes/counts.

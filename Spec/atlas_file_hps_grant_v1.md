# DOS2ab/ac: source-only HPS grant crossing and trusted C binding

## Scope and trust boundary

The prior grant echo accepted a coherent CPU-domain offer from a test
fixture. The new AFGE relative HPS-only port is a single outstanding
bundled-data mailbox into the CPU domain. The independently witnessed
transport identity (actual AFSB ARM, owner, boot, opaque lease, live/
fenced) is not created by this port. A trusted serialized HPS supervisor
must have successfully admitted the original mount witness and produced
the epoch via `atlas_sup_bind`. The untrusted guest never accesses this
window or supplies a tuple, epoch, sequence, grant or physical address.
A real privileged mapping and independent native-owner/boot/mount
witness on the board are still open. No media or actual board access.

The CPU echo accepts only a coherent complete offer, an exact current
transport tuple, nonzero fresh epoch and a live armed transport. It
rejects an active replacement. Source staging is frozen until accepted
or discarded, with a staged sequence and exact full-width word mask;
no partial or duplicate writes, out-of-order GO or wrong ACK.
The mailbox carries the entire offer atomically; only the control
toggles cross two-flop synchronizers. Common reset and stable data path
constraints are required; asynchronous individual reset release is
synchronized with each clock. This is RTL protocol evidence, not actual
physical metastability or timing qualification.

Stop/access loss or malformed writes cause a dominating stop level;
send no new grants, discard any late result, wait for both domains
drained and CPU stop observed, no active grant, then explicitly clear
and resume. Loss of local CPU reset state is also latched: a queued
pre-reset offer cannot revive after the reset deasserts. It requires a
fresh observed STOP before proceeding. CPU-side loss of independently
witnessed transport immediately masks the echo; HPS-side stop is subject
to the explicit synchronization latency. No automatic replay.

## Relative AFGE word register contract

All accesses are privileged ordered 32-bit words. Reads of unsupported
addresses return zero. Invalid write latches a stopped error; only
STOP is always allowed while accessing the port. No absolute address.

| Word | Meaning |
|---:|---|
| 0 | Capability AFGE `0x41464745` |
| 1 | Status bits 0 access, 1 can stage, 2 visible reply, 3 error, 4 stop, 5 CPU stop seen, 6 both drained, 7 pending, 8 outstanding, 9 active echo observed, 10 CPU reset inhibit |
| 2 | Next sequence, zero = exhausted |
| 3 | Seven-bit stage mask |
| 8 | Explicit sequence |
| 9–12 | Boot low/high, lease low/high |
| 13 | Owner, upper 16 bits zero |
| 14 | Epoch from admitted trusted C supervisor |
| 16 | GO key `0x474f2121`, requires all seven words, exact sequence |
| 17 | ACK exact visible sequence |
| 18 | STOP=1; resume=0 only after stopped+drained and clear |
| 19 | CLR key `0x434c5221`, only stopped+drained |
| 20 | Actual accepted-edge reply sequence |
| 21 | Accepted 1/denied 0 |
| 22–26 | Actual accepted boot low/high, lease low/high, owner (zeros if denied) |
| 27 | Actual accepted epoch (zero if denied) |

## Composition and C operation

`atlas_file_authenticated_mmio` combines existing AFSB and separate
AFGE. Actual guest commands require active grant. AFSB can ARM before
AFGE install; once the grant was live, its loss masks guest service
directly and causes independent registered withdrawal of transport.
No combinational feedback through the echo live signal.

C `atlas_file_hps_grant_bind` first confirms independent mount witness
and stopped/drained AFGE, then calls the existing actual durable
supervisor bind/ARM. Only its returned epoch is used. It stages the
complete tuple, verifies sequence, stable actual CPU accepted-edge tuple/epoch twice, exact ACK and
active readback; on ambiguity stop+revoke (no repeated GO). Normal
finish independently verifies AFSB guest idle, withdraws it and then
drains AFGE. Pump requires the independently live witness and active
grant. A retained uncertain storage result still requires the existing
read-only recovery. All callbacks are serialized and bounded; no
privileged mapping, daemon, filesystem mount or physical access in these
sources. A future Linux board adapter must own the privilege boundary
and provide ordered full-width access, CPU-domain native owner proof
and actual mount witness.

## Acceptance

Directed forced and staggered clocks; missing/partial/duplicate stage,
wrong sequence/ACK, tuple mismatch, reset, revoked access, late delivery
and replay. Actual native CPU ROM + read-only grant echo + AFSB + C
supervisor and synthetic regular image, no direct fixture grant install.
Injected uncertain HPS responses must drain with unchanged image and no
duplicate or guest request. Existing grant echo and preceding
native routines must remain verifiably functional.

A corrupted but nonzero epoch was specifically reproduced in the initial
adapter: the CPU could accept a newer epoch while the C bind incorrectly
reported its original epoch. The full actual CPU accepted-edge identity
and epoch now return in the immutable response and are compared twice
to the C admission result before ACK. The controller cannot silently
accept a coherent but incorrect new epoch. Reset/revocation remains
independent of this response.

## Verified evidence

- Final AFGE RTL SHA-256 `eeb419fd9014d7b4cd08c1a0f4d83f02d19b36846a379c4f961a1b61c3fce041`.
  Six modeled clock ratios (3:5, 5:3, 1:8, 8:1, 4:7, 7:4),
  7,465 checks, 42 observed installs, nine compiling omissions rejected.
  The original implementation reproduced a queued pre-reset offer being
  installed after CPU reset. The sticky inhibit + STOP handshake now
  prevents this. A separate actual positive wrong-epoch fault originally
  produced an incorrect bind success; full accepted-edge echo now rejects it.
- Exact unchanged DOS2aa candidate ROM
  `9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b`.
  The same native CPU and AFSB service now use actual C AFGE admission
  including real register transactions across RTL; direct grant fixture
  is disabled in this profile. Ten application scenarios (44 exact file
  exchanges) include successful 515/1,020 byte saves, abort, corrupt
  COMMIT/RELEASE, actual AFGE STOP between blocks, verified blocked-write
  and read timeout and guest status queries; service has no new guest
  data or raw grant authority. Two modeled HPS clock half-periods 2 and
  7. Original image retained on denied/aborted writes, uncertain
  mutation independently reconciled; exactly one AFGE GO per file session.
- Ten native HPS bind/lifecycle cases: nine injected faults (incorrect
  capability, lost GO or ACK, torn reply sequence, HPS access loss, lost
  witness, zero or wrong positive epoch, wrong owner) and real finish/
  stale lease denial/fresh lease rebind. All preserve the previous image,
  no guest writes, no extra GO, verified stopped/drained. On lost access
  physical availability is simulated; the explicit later finish is
  independent withdrawal, never retrying the offer or storage mutation.
- Prior echo 224 directed + 8,192 randomized checks, prior AFSB three
  clock ratios and exact prior native STREAM regression pass. Ordinary
  515-byte model path 1,013,783 retired instructions, unchanged against
  the prior fixture path; slow HPS case 1,013,795 (+12), not board latency.
- Generic Yosys 0.52 / ABC LUT6 structural estimate: independent old
  echo 399 LUT / 274 FF; new AFGE including echo and mailbox 1,332 LUT /
  1,602 FF (+933/+1,328). No SCC and no check errors, including the
  unmapped integrated AFSB+AFGE composition. These are not Cyclone V
  ALMs, placed timing or actual CDC constraints. Actual board Qsys,
  protected native-owner witness and privileged HPS/Linux device/file
  mapping remain separate. C compiled with native C11 strict warning
  checks, not physical Cortex-A9 acceptance.

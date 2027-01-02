# ADR1 clean modal lifecycle supervisor (source-only)
The ordinary ADPH1 source profile proves one transaction. A later
normal dialog must not be opened by resetting nonce/high-water state,
guest gate bits, or a host message. Separate coordinated scope rearm
from reset-only fault recovery.

This first candidate handles a successfully admitted, captured modal.
It latches exact independent context (boot/generation/owner/profile/
mode/bank/action/serial/ticket/first/rows/key sequence) with a strictly
increasing serial and ticket in a fixed boot/generation epoch. Only
when the actual stage capture proof *and* ADM1 release allowance are
present does it issue one CPU-clock release pulse. The same trusted
pulse must ultimately feed stage ordered scrub, capture proof retirement,
and ADM1 provenance latch. The latter remains live through choice and
cleanup. Guest writes or HPS transport ACKs are not release authority.

A matching ADM1 result ACK accepted after native scrub and gate
relinquishment transfers the terminal proof to the supervisor. It
waits for the independently verified native cleanup and actual joint
AOI1/ADP1 drains (all supplied already safely in the CPU domain), then
issues one exact intent ACK. Only observation that the notice actually
cleared, with cleanup and drains still true, issues one scope rearm
pulse; serial/ticket high-water is kept. Stage and C nonce state is
not reset. Context or epoch loss, a fault in any participant, premature
ACK, or replay is a sticky fence, never a normal rearm.

This is an isolated supervisor, not production integration. Connecting
the pulse to release-aware capture, hot/admission rearm and notices,
actual repeated native/RTL lifecycle, clean pre-catalog abort and
partial-fault recovery still require separate tests. No physical map,
file dispatch or board access.

## Evidence
106 unit checks: two successive synthetic clean lifecycle transactions
without epoch reset, independent serial/ticket monotonicity, missing
stage proof, premature free gate/ACK, changed epoch or context, lost
native-clean witness, participant failure and notice loss. Three actual
ordinary ADPH1 GUI result traces and four actual ADPC1 denied/loss
traces replayed through the jointly wired admission, choice and
supervisor scopes: 4,238 retirement events, 7,479 checks. Valid
selection/cancel yields exactly one release, actual scrub proof before
gate relinquishment, exact result ACK, exact intent ACK and rearm pulse
only after observed notice clear. Owner withdrawal before/after choice
and unowned entry fence; a parser refusal does not yet rearm. The
captured-stage/drain and notice-clear inputs are explicitly modeled
fixtures in this replay; no actual scope rearm integration is
claimed. The source-only ADPH1 ROM is unchanged.

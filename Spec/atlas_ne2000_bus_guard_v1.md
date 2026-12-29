# M6n2d11c — portable per-word lease guard / trusted-provider contract

The portable C guard wraps the existing relative `atlas_ne_bus` callback.
It is bound once under independently provided exact nonzero boot lifetime,
lease and session. The provider has two functions: coherent read-only
`observe` of current authority and `transfer(expected_id, ...)` for one
full-word transfer; the latter must independently enforce the exact tag
on the real accepted request edge and bind the actual response consumption
to the same identity. The guard does not allocate generations, implement
a physical device, authenticate an HPS process, or control real fences.
The optional tagged RTL gate is a cooperating hardware consistency check,
not a substitute for trusted HPS ownership/privilege.

Before every single underlying word, observe the authority and require
continuous exact equality. If authority was already absent, unknown or
wrong, stop locally and return definitive REFUSED: no underlying word was
offered. Restrict addresses to the existing relative six-bit index.
The provider reports OK only after consuming an actual successful reply,
REFUSED only for an unambiguous no-acceptance/error, or UNCERTAIN if the
outcome is not known. After a word, observe current authority again. A
known refusal remains REFUSED; a possibly effective request followed by
loss, uncertainty or invalid provider outcome becomes UNCERTAIN. No read
data from this context is published. Revocation/close or detected reentry
is sticky and no further underlying access occurs. A provider-reported
UNCERTAIN with unchanged, known continuous authority does *not* on its own
retire the guard; the higher-level runner may explicitly capture an exact
held response. The guard never reissues, acknowledges or recovers on its
own. A zeroed replacement guard cannot be used to circumvent the
independent trusted owner and revocation discipline.

The observations are consistency checks, not a proof of real physical
fencing between software calls. A malicious/incorrect provider could lie;
production HPS authorization, nonreused boot lifetime, coherent tagging,
bounded actual responses, raw reset/fence/drain and physical CDC must be
proved independently. The caller serializes access; callbacks are bounded
and non-reentrant. An external sink's send result remains a separate
transaction not authorized by this guard.

## Evidence

- 195 exact C fixture checks, initial/pre-access rejection, post-access
  loss, unknown observation, definitive refusal, continuous uncertain
  outcome, no leaked stale data, invalid provider result, reentry,
  explicit close and invalid relative offsets. Eight deliberate semantic
  mutants rejected. Native ASan/UBSan pass with leak detection disabled
  due sandbox restriction, no allocation; GCC static analyzer clean.
- ARMv7/Cortex-A9 hard-float static fixtures under QEMU user-mode pass
  identical counts, including all earlier frame/loop/codec suites.
- `--tagged --lease-provider` actual three-clock logical NIC test:
  8,295 assertions, 118 guarded relative transfers, 240 coherent fixture
  observations. Explicit six words bind the expected request and response
  tags; actual accepted malformed envelope SUBMIT is followed by forced
  fixture lease replacement before provider returns. Old guard reports
  UNCERTAIN, issues no further transfer; fresh independently observed
  lease captures exact retained request/reply and ACKs it once without
  re-submitting the packet. Two real envelopes, two real ACKs, drained.
  No physical HPS memory or network access.

```sh
python3 Tools/test_atlas_ne2000_bus_guard.py --mutations
python3 Tools/test_atlas_ne2000_bus_guard.py --sanitize
python3 Tools/test_atlas_ne2000_host_full_cosim.py --tagged --lease-provider
```

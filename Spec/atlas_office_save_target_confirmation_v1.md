# AST1: explicit, typed SAVE target confirmation (source-only)

This private C policy layer is a proposal gate for **existing** and
**new** SAVE targets. It is not the native name entry widget,
confirmation dialog, storage grant, production HPS source, arbitrary
guest API, physical address or durable write. No user media is read or
written by these tests. The already existing ordinary row resolver
still refuses existing SAVE with EXISTS; an ordinary Enter does not
authorize overwriting.

## Independent confirmation authority

A dedicated constructor binds the existing independently qualified
native result observer and an additional independent confirmation
observer. The latter must prove that the exact target was presented
and a **later, explicit** separate confirmation/rejection event was
observed in the trusted UI. It must not simply echo caller data.
This source-only API does not yet implement that observer in RTL/ROM.

An observation contains the exact native row-result identity
(serial, ticket, owner, index, profile, mode, bank, SAVE/cancel flags),
a nonzero monotonically increasing confirmation nonce, a key sequence
strictly newer than the original notice, explicit approval (0/1) and
17-byte zero-terminated/padded name. The binder holds the original
result across incomplete confirmation requests, rejects result drift,
then compares two actual independent confirmations and reobserves the
original held row before spending the confirmation. A replay, mismatch,
invalid shape, ambiguous callback, stale notice or changed catalog
fails closed. No automatic retry with a new nonce. A declined prompt
cancels the selection. The existing independently guarded broker still
revalidates exact catalog, receipt and notice immediately before
returning a one-shot plan. The observer must separately enforce that
the key is newer than the row decision, not only the original notice;
the C layer's sequence comparison is a lower bound, not sole proof.

## Existing target versus new target

* Existing target: name is derived from the exact issued row (not
  passed from the application), confirmation must show that exact
  name, and only explicit approval may yield replace=1.
* New target: private fixture sentinel 510 is outside every real
  catalog row (0..255) and distinct from cancel (511). Only the
  dedicated new-SAVE resolver accepts this sentinel, and only with
  SAVE, exact page identity and coherent independently observed typed
  filename. Hidden nonzero bytes after the first NUL are refused.
  Existing-name collision returns EXISTS, not overwrite. The broker
  accepts only the profile's canonical ASH/ADB name. Wrong extensions,
  traversal characters, lowercase and invalid lengths return
  a typed name error. New target never sets replace=1.

The private sentinel is deliberately **not** an allocated guest or
native ABI value. Future native UI must implement actual new-name
entry and overwrite confirmation, explicitly make the safe default
"Cancel", and prove the displayed target and separate key or mouse
event. Only subsequent independent grant binding and the existing
durable SAVE service may consume a successful plan; UI success must
follow durable receipt and confirmed withdrawal, not this proposal.

## Evidence

`Tools/test_atlas_office_save_confirmation.py` passed 83 actual C
guarded-catalog proposal checks: positive existing/new, absent
confirmation, explicit reject, stale/ambiguous/torn proof, row drift
including pending confirmation, wrong identity, exact name and later
key check, nonce replay across two successful decisions, old name
collision, bad name/extension, hidden suffix, missing terminator, disjoint entry points and new targets
in empty catalogs for all three profiles, plus DB overwrite proposals.
Each fixture uses a disposable regular-file AtlasFS store and checks
exact unchanged bytes and receipt; no grant or write occurs.
`Tools/test_atlas_office_save_confirmation_mutations.py` rejected 11
independently compiling weakenings, including accidental replace on
a new name and permitting ordinary rows through the new-target entry.
The existing ordinary binder passed its 56 checks unchanged.
Cortex-A9 hard-float object compiles with warnings as errors.

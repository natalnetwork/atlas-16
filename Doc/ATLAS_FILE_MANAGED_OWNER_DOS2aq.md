# DOS2aq — Managed native owner proposals from durable service state

This host-side managed C service profile supplies the next owner identity
from the actual durable journal and guarded backing store, not from
caller-provided boot/lease fields or a guest request. The independent
physical FPGA board supervisor/provider is still absent. Publishing an
owner proposal to a real board, the actual protected MMIO transport,
generated Qsys and true HPS/FPGA/USB acceptance remain separate.

## Managed entry and lifecycle

A trusted administrator opens the actual C service with
`atlas_file_hps_service_open_managed`. The legacy open/bind exists for
previous reference tests; it is not the managed board profile.
Managed direct `atlas_file_hps_service_bind` denies all ingress, even
with the correct raw board-identity witness and no pending plan.
One must first successfully finish startup recovery and verify the
actual idle native service, clear journal, original guarded roots and
both AFSB/AFGE STOP/drain statuses.

1. `atlas_file_hps_owner_prepare` accepts only a nonzero owner ID
   chosen by the trusted host policy. It captures the actual persisted
   journal boot/serial, current independently inspected backing
   receipt, and rechecks the drain and journal. It allocates the
   next increasing lease number from this service instance. A new
   durable boot arises only through the existing journal open.
2. The opaque plan holds this boot, lease, owner, receipt and journal
   serial. `atlas_file_hps_owner_view` returns copies of the immutable
   proposal. It conveys no native permission. Cancellation consumes
   the number; a later proposal in the same boot cannot reuse it.
3. While a plan exists, a second plan, direct or ordinary bind,
   ordinary finish/close and external native release lease are denied.
   The owner must independently establish the proposed identity
   through the eventual trusted board provider.
4. `atlas_file_hps_owner_activate` consumes the plan at any actual
   attempt, successful or denied. It checks managed mode, idle and
   actual drain, exact original clear journal boot/serial, exact
   current guarded receipt and **both** independent actual port-live
   callbacks. Only then calls the real supervisor's grant bind;
   that code re-inspects the current receipt and validates actual
   live transport authority on every critical boundary. A proposal that fails these
   prechecks issues no transport GO. Subsequent transport failures are
   handled by the existing independent revoke/fencing rules.
5. The native file operations are precisely the already tested
   AFSB/AFGE/RPC path. No new ROM instructions or register aperture
   is added. An invalid or ambiguous activation is not replayed.
   On a dirty transport the original finish/recovery rules apply;
   a pending journal cannot yield a new proposal until recovery and
   final drain have both been verified.
6. Cancellation also checks the actual native gate; uncertainty
   fences the service. Broker release and owner-plan exclusivity
   share the same service object. A clean certified external release
   does not advance/replay a guest owner. Process teardown invalidates
   outstanding plans rather than reporting a successful withdrawal.

The proposal is not an authorization to access the FPGA or a credential.
The external board owner withdrawal and authenticated publish path must
still be implemented and independently reviewed. A cooperating privileged
host cannot use a mutable caller boot/lease or arbitrary raw MMIO word
as a substitute for this managed service; no arbitrary guest-selected
owner ID is supported. Current journal boot durability relies on the
existing guarded regular-image journal path, not physical FAT32 or
removable media persistence.

## Evidence

- Six actual C/pinned native ROM/CPU RTL groups: managed normal,
  mutated copy/incorrect independently observed owner, actual changed
  generation, durable boot reopen (boot+1, lease restarts at 1),
  lost internal root and failed cancellation/drain. Valid looking
  raw caller ingress is denied even before a pending plan, and a
  duplicate plan/release/final close is denied during one.
- Two actual integrated broker cases: managed normal scoped unmount
  followed by a newly issued native owner; pending owner prevents
  release before preparation. Actual namespace/umount calls are
  wrapped and external metadata synthetic; no physical operation.
- Actual 515-byte native guest file-save operation with managed
  proposal and independent simulated board owner: five exact wire
  request/reply pairs including COMMIT and RELEASE, full resulting
  image and retained prior independently verified, 1,013,783 retired
  guest instructions, 1,029,719 independent RTL witness checks.
- Actual lost/corrupt COMMIT response: durable storage correctly
  completed, original wire results retained, 1,032,244 retired guest
  instructions, 1,044,989 witness checks. Both a pending journal
  and recovered-but-not-drained journal denied any new managed owner;
  a fresh proposal and cancellation succeeded only after verified
  final drain and explicit recovery. No blind write replay.
- The two native guest retirement counts equal the earlier legacy
  service baselines. This is measured RTL instruction equivalence
  for those exact paths, not a physical HPS latency measurement.
- Seven compiling managed-owner mutations rejected, including raw direct
  ingress bypass, reused lease, wrong durable boot, concurrent release,
  canceled high-water rollback, skipped final drain and receipt substitution.
- Actual managed C service compiles for ARMv7 Cortex-A9, GCC 14.2.
  Earlier release-lease and service configuration regressions were
  repeated.

Reproduce with Python 3, Icarus Verilog 12, pinned FreeSans
and C compiler/OpenSSL development headers:

```sh
python3 Tools/test_atlas_file_hps_service.py --case 'managed-*' \
  --font /path/FreeSans.ttf --iverilog-root /path/iverilog/usr
python3 Tools/test_atlas_atx3_file_stream.py --managed-service \
  --case two-chunks --font /path/FreeSans.ttf --iverilog-root /path/iverilog/usr
python3 Tools/test_atlas_atx3_file_stream.py --managed-service \
  --case corrupt-commit --release-gate-proof \
  --font /path/FreeSans.ttf --iverilog-root /path/iverilog/usr
python3 Tools/test_atlas_file_hps_managed_mutations.py \
  --font /path/FreeSans.ttf --iverilog-root /path/iverilog/usr
```

No real media, physical address access, vendor fit, physical HPS
implementation or device unmount is claimed. Next implement the
separate durable-authenticated board supervisor transport and real
qualified mapping/board acceptance, then the native public file
routing; do not generate authority from the guest.

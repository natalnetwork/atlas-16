# M6n2d12a — retained ordinary service authority allocator (h_clk)

The existing opt-in tagged gate compares request and response-reader
identity but deliberately does not mint leases. This module owns the
ordinary service lease high-water within a coordinated full-system
boot. No privilege, actual HPS mapping, external boot identity
provisioning or real ETH0 is introduced.

## Design contract

All inputs are coherent in h_clk. A trusted supervisor, **not ordinary
packet traffic**, exclusively drives boot identity, current accepted NIC
session, session validity, external fence and explicit grant request.
A later protected HPS/CDC adapter must enforce that separation and
must deliver an accepted session from the actual admin reconciliation;
an arbitrary claimed session here is not evidence that it is real.

- Coordinated reset samples a nonzero boot lifetime. A change or zero
  thereafter locks authority until coordinated reset. A trusted boot
  provider must ensure the lifetime is never reused across such resets.
- The current session is independently supplied. Valid nonzero
  sessions must never regress across this boot, even while fenced;
  regression or valid zero causes a sticky protocol fault. Valid-low
  is withdrawal, not a reset; repeating the last session later is
  allowed but requires a fresh lease. Session change revokes a live
  grant immediately; no new grant without an explicit request.
- Start stopped with high-water zero. A grant must have matched
  expected prior high-water, lifetime and current session. A one-cycle
  low-valid rearm under coherent, unfenced authority is mandatory
  before any attempt. Any attempted valid edge consumes the arm,
  including a refused request. Grant acceptance increments the
  monotonic high-water exactly once, captures session and spends the
  lease even if immediately revoked. No wrap; maximum legal lease
  is valid once, then no further allocation. The reduced limit in the
  directed test models saturation, not a shorter production identity.
- Hold fence during at least the settling cycle after allocation so the
  tagged gate samples the new identity before any ordinary transfer.
  Authorization is live only when the allocated session still agrees
  with independently supplied current session and there is no reset,
  external fence or sticky fault. Revocation/withdrawal masks authority
  **combinationally**; the rising h_clk clears the local grant. New
  lease allocation requires that revocation have been sampled. The
  high-water is retained, no automatic re-grant on release.
- Outputs lifetime, lease and session are coherent retained identities;
  only authorized && !ingress_fence constitutes current authority.
  Inactive historical identities are not a grant. Fault is sticky.
  The C guard's coherent observation must come from the protected
  endpoint, not independently torn reads of these fields.
- The gate continues to distinguish stale request and response-reader
  tags, flush local staging on fence, and preserve the actual accepted
  NIC envelope. This allocator does not retire or replay any request.

## Verification plan

1. Directed real allocator plus real existing ingress gate and packet
   adapter: startup closed, invalid/held grant, exact grant, settle,
   exact read, wrong high tag, held reply revoked mid-cycle, no same
   lease reactivation, grant expected identity filtering, accepted
   real envelope retained and exact replacement ACK, independent session
   invalidation/change, saturation, sticky regression and boot change.
2. Mutate key rules (expected identity, arm, increment, immediate fence,
   session compare, exhaustion, fault persistence) and require failure.
3. Generic synthesis + SCC and original gate regression; no FPGA fit
   or physical clock qualification.
4. Compose optional managed wrapper with existing tagged three-clock NIC
   without altering default profiles; verify the actual fixture path
   with controlled coherent admin session and explicit supervisor grants.

## Implemented and verified

- Directed real ingress gate/adapter: 223 checks, 33 accepted relative
  accesses, 32 consumed replies (one fenced), one actual packet and
  exact ACK under replacement lease. 13 deliberate semantic mutants
  rejected. Saturation tested using a reduced limit; production limit
  is all 64 bits.
- Independent randomized executable transaction model: 6,000 cycles,
  24,000 pre/post output/identity observations, 241 allocations,
  210 revocations, 261 sticky faults. Actual module compared using
  only external ports.
- Real managed tagged three-clock NIC C provider: 8,297 assertions,
  118 transfers/240 coherent observations. Generated lease 1 is
  revoked after actual SUBMIT; old guard refuses further words.
  Allocator generates lease 2; new owner recovers exact retained
  response, one ACK, no replay. Simulated trusted supervisor only.
- Generic flattened Yosys 0.52: standalone owner 325 FF bits/64 cells,
  no memory; actual tagged baseline 9,637 FF bits/3,601 cells and
  managed 9,962/3,665; all seven memory shapes identical (four packet
  SRAMs); no latches, logic loops or undriven nets. No fitted FPGA
  timing/CDC/physical proof.
- Prior tagged provider and unchanged default actual full regression
  PASS 8,295 and 2,280,163 checks respectively.
- Managed extended actual C/RTL stress PASS 6,781,028 checks,
  2,378,712 reads, 914,766 writes, 12 admin, three RX/FCS frames,
  1,694 snapshot TX bytes. Maximum RX and TX 1514-byte frames,
  exact offline loopback and retained STOP/LOST/newer session.
  101,264 RX steps, 81,620 TX steps; no physical wire access.

The optional managed frontend uses a separate privileged synchronous
supervisor interface and the existing tagged frontend. The ordinary
bus cannot request an allocation. Current session may remain available
for explicit retained-view reconciliation after transport loss; it is
not an assertion that the NIC currently allows packet admission.
The actual trusted session bridge, boot uniqueness across resets,
authenticated process/edge binding and physical fence/drain are
still independent requirements. Neither the fixture nor a sideband
tag constitutes authentication.

```sh
python3 Tools/test_ne2000_service_authority.py --mutations
python3 Tools/test_ne2000_service_authority_random.py
python3 Tools/test_ne2000_managed_mmio_structure.py --yosys /path/to/yosys
python3 Tools/test_atlas_ne2000_host_full_cosim.py --tagged --managed --lease-provider
python3 Tools/test_atlas_ne2000_host_full_cosim.py --tagged --managed --stress
```

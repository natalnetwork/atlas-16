# M6n2d12b — protected coherent observation of ordinary service authority

The managed h_clk allocator exports coherent lifetime/lease/session
and service authorization, but a C provider reading six independently
live words could construct a torn identity. Add a separate, optional,
privileged h_clk relative observer port. It cannot grant or revoke
packet authority, issue ordinary requests, consume a NIC response, or
create a physical mapping. A real protected HPS observer adapter must
supply exclusive observer authorization and a fence, independently of
ordinary packet authority. The ordinary service itself cannot drive
these privileged ports without external trusted mediation.

## Contract

- The full source identity and normalized authorization (authorized
  and all three IDs nonzero) are sampled together at CAPTURE acceptance.
- A captured snapshot stays held until RELEASE. Capture cannot
  overwrite an existing snapshot. If any identity or authorization
  changes while held, sticky invalidation prevents the old snapshot
  from becoming authorized again even if its identity later returns.
  Validly sampled low authorization is a coherent inactive view;
  malformed source claiming authorization with zero IDs invalidates.
- Invalidated snapshot words read as zero. The status has PRESENT and
  INVALID set, never AUTHORIZED. A read accepted before change may
  have returned an old word, so the software must validate the
  release result and not publish partial words.
- RELEASE returns the current snapshot status at the release edge,
  including any already-observed or currently combinational change.
  It clears only the local observation slot. This is the final check
  before publishing a coherent observation. A change after the edge
  remains possible, so actual packet request and response consumption
  still bind the expected exact tag at their own accepted edges.
- Observer fence or withdrawal immediately masks access and response,
  then flushes only this local observation slot at a sampled clock edge.
  It does not fence ordinary traffic or change source identities.
  An ambiguous observer command never triggers automatic recovery.
- One outstanding request/held reply; no overtaking. Reply immutable
  until consumed or independently fenced. Full 32-bit words only.

| Relative word | Read | Write |
|---|---|---|
| 0 | 0x4e413031 ("NA01") | 1 CAPTURE, 2 RELEASE |
| 1 | status: bit0 PRESENT, bit1 AUTHORIZED, bit2 INVALID; reserved 0 | rejected |
| 2/3 | lifetime low/high | rejected |
| 4/5 | lease low/high | rejected |
| 6/7 | session low/high | rejected |
| 8–15 | rejected | rejected |

CAPTURE/RELEASE successful writes return snapshot status (at the
acceptance edge); other invalid accesses error without effect. Read
identity only while held (zero if invalid). Status is zero before
capture. No absolute address.

## Portable observer

Use a distinct trusted relative full-word bus callback. On initial
bind read identity signature once; CAPTURE, STATUS, six identity
words if authorized, then RELEASE. Validate both captured status and
final release status. Output is initialized to zero and never contains
partial or invalidated identity; a coherent inactive snapshot returns
true with authorized false and zero IDs. An invalidated view returns
false (but may try a new capture later after successful release).
Malformed status, invalid IDs for an otherwise valid grant, failed /
uncertain transfer, release failure, or observed reentry close the
observer context, without automatic retry, cleanup, guessed release,
or reset. An independent trusted fence and a genuinely new observer
context are required. The observer is separate from the per-word
packet guard; a coherent observation is not authentication.

## Verification plan

- Directed real managed source allocator + observer port across revoke,
  same identity retry, new grant, partial words, held response,
  observer-only fence, invalidated source and exact release status.
- C unit fixture with every possible transfer failing / uncertain,
  invalidated capture/release, reentry and malformed status.
- Optional full composed NIC with real observer RTL and C provider,
  genuine managed lease replacement after accepted SUBMIT, exact retained
  state ACK without replay. Legacy profiles unchanged.
- Generic synthesis (no packet RAM change or SCC), no physical proof.

## Implemented evidence and measured performance boundary

- Directed real allocator/view: 238 checks, 56 accepted requests,
  55 consumed replies (one independently fenced); 12 deliberately
  broken hardware variants rejected, including a changed identity
  that returns before release, explicit partial word and source
  malformed-identity rejection. Observer-only fence leaves the
  actual service allocator active.
- Portable observer: 770 exact checks, all transfer positions
  tested with both refusal and uncertainty, reentry and malformed
  status/identity/transition; ten deliberate semantic mutants
  rejected. ASan/UBSan and GCC analyzer clean; ARMv7 Cortex-A9
  hard-float static binary under QEMU exact same 770 checks.
- Actual optional observed managed three-clock NIC C provider:
  6,875 checks, 104 ordinary transfers, 215 observations / 1,936
  protected relative observer words. True accepted SUBMIT, real
  lease1 -> lease2 replacement, old guard disabled, exact retained
  ACK without replay. Mid-observation actual lease replacement
  invalidates the snapshot, no torn identity published, fresh
  lease3 read successfully; old guard refuses further words.
  The fixture binds exact packet tags independently at every word.
- Generic Yosys 0.52 standalone view 229 FF bits/91 cells, no RAM.
  Flattened managed baseline 9,962 FF bits/3,665 cells, observed
  10,191/3,757; all seven memory shapes (four packet SRAMs) unchanged,
  no latch/SCC/undriven nets. Not a Cyclone V fit.
- Unchanged managed provider regression 8,297 and untagged full
  default 2,280,163 checks.
- **Performance counterexample:** complete guarded frame test under
  the established 16,384-clock test fixture source-idle budget
  produces real TIMEOUT code 10 before the first byte (0/60 actual
  byte edges). 87 service steps, 1,786 ordinary transfers and
  32,221 observer words including startup/retirement. Exact ACK,
  no commit, no receive IRQ, unchanged guest current ring page.
  This is a safe timeout, not a received frame. The observed per-word
  protocol is too expensive for RX at the existing diagnostic budget.
  This does not measure physical HPS latency. Do not silently relax
  production timeouts; use reviewed bulk/FIFO transport and keep
  exact authority fencing. A separate intentionally relaxed fixture
  is used solely to test functional path independent of throughput.

```sh
python3 Tools/test_ne2000_authority_view.py --mutations
python3 Tools/test_atlas_ne2000_authority_observer.py --mutations
python3 Tools/test_atlas_ne2000_authority_observer.py --sanitize
python3 Tools/test_ne2000_observed_mmio_structure.py --yosys /path/to/yosys
python3 Tools/test_atlas_ne2000_host_full_cosim.py --tagged --managed --observed --lease-provider
python3 Tools/test_atlas_ne2000_host_full_cosim.py --tagged --managed --observed --guarded-frame
python3 Tools/test_atlas_ne2000_host_full_cosim.py --tagged --managed --observed --guarded-frame-slow
```

The intentionally relaxed 262,144-clock *diagnostic fixture* also
passed functional RX using fresh complete observations before/after
each packet word: 1,527 frame steps, 29,626 ordinary transfers /
59,260 observations and 533,341 protected observer words (including
startup); 1,661,866 assertions. The real source counter reached
98,738 clocks. All 60 frame bytes, header, FCS and receive IRQ were
exact. These figures explain the original timeout; they are not a
production deadline change or physical throughput claim.

M6n2d12c retains a coherent immutable observation for one lease and
checks actual status once per observation. This optimization passed
at the original 16,384-clock fixture budget; see the separate
[monitor contract](atlas_ne2000_authority_monitor_v1.md). The actual
default RTL timeout remains 4,096 clocks and has not been qualified
for this guarded transport. Bulk/FIFO work is still necessary.

Actual observed-wrapper extended direct relative frame-path stress
also PASS 6,781,028 checks, 2,378,712 reads, 914,766 writes, 12 admin,
three RX/FCS frames, 1,694 TX snapshot bytes, max 1514 and exact
offline loopback. This regression does not use a monitor on every
relative word; the separate guarded 60-byte RX/TX test proves that
path, rather than claiming guarded maximum-frame throughput.

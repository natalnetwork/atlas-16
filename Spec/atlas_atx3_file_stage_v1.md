# DOS2s — private event-bound ATX3 payload staging

## Boundary

Explicit opt-in candidate, pinned to the exact DOS2r ROM
`c81b4299e2e1430a60a320c42020f3df5205b64aa1c5927d59ff00a3817ad8b8`.
No public API or assigned public service ID, no actual file operation, no
HPS credentials or lease creation, no production ROM/physical media claim.
The experimental opcode SYS42 is enabled only in this candidate loader.
It captures bytes, not a filename/handle/operation/receipt, and never
arms the private native file dispatcher. Default profiles remain unchanged.

## Semantics

An application may use the internal candidate SYS42 while building a UI
frame during a KEY/ACTION event. Stack args: logical heap-word index
followed by byte count 1..512. The VM's protected local work heap starts
at RAM320, has the immutable loader-declared extent (1..2048 words), and
uses little-endian packed 16-bit words. Stack depth and signed/unsigned
bounds are checked before any buffer write; the requested byte count
may not exceed twice the number of remaining words. An odd last byte
is masked with 0x00ff. The fixed 256-word stage buffer is cleared and
the input copied in order. The app can alter its heap afterwards but
the captured bytes remain immutable. No raw address is exposed.

RAM3640 is a **private** phase marker: zero absent; 1 speculative
capture; 2 committed event capture, not permission to transmit. 3641 length,
3642 owner, 3643 display mode, 3644 work state bank, 3645 source index;
3646..3652 private copy/error/scrub scratch. Stage data 4992..5247,
phase-local within the old application file-input span, is separate
from the actual private file-request PAYLOAD at 4736..4991. Typed stage
is bound to the granted owner and current VM event; no app-written
boot, lease, TX, frame, native pointer or raw HPS request is accepted.
A key/action grant is a trusted fixture assumption in this candidate.

The previously verified bank6 loader gate is shared only within this
new opt-in profile, with BUSY7 and distinct role EVENT14 for payload
capture (loader remains EVENT13). Restore/readback and redundant original
selector token are retained; page scope verifies no active BASIC, file
or ARM, live owner/high-water/authorization, lease marker and exact
event/mode. No selector/data-MMIO access is available to the guest VM.
Only the original trusted private native dispatcher can access file
transport; stage marker2 does not set ARM.

After successful YIELD and actual restoration of the DDR state-bank
selector, the stage owner, requested mode and work bank are rechecked
**before** publishing the committed VM state/mode. Only then is marker2
published, followed by the normal event-success status. A failed event
scrubs its speculative stage and preserves the prior committed state.
A duplicated request in an event fails and scrubs; an unconsumed committed
marker denies a new event. Actual owner-revoke on normal app exit clears
the entire staged span and metadata. A stale launch after a new file
read traps without touching the stage/file-input span, because blindly
scrubbing that shared range at the later launch could destroy freshly
read bytes. An injected commit owner fault traps before new active
state/marker publication; the inaccessible speculative bytes are not
a grant. A physical reset/trap recovery and production trust adapter
still require explicit implementation and acceptance.

## Measurement

Final candidate ROM SHA-256:
`b4a6d30f0b0b215b65d70a9b97683ca2db750b4b11a7a49ae98754748e027994`.
Common 24,574 of 24,576 words (two free); page6 672 initialized words.
More common ROM recovery will be necessary for a complete application file
request/receipt path. This prototype does not commit a public ABI.

16 actual synchronous native CPU/IR2/DDR cases, exercising actual shell
START and KEY, actual executable app-produced SYS42 args (not fixture
descriptor), app UI/event state bank and exact stage data; 1,573,085
checks, 458,708 retirements, 8 precise injected IRQs. Five event commits
including four valid payloads and a stale-launch scenario; five denied
scope/commit cases, other invalid argument/event paths fail without
publication. 4-byte and odd 3-byte payload, maximum 512 bytes, last
valid heap word, source mutated afterwards, zero/oversize/negative index/
overrun, duplicate capture, subsequent event stack failure, unconsumed
marker, actual normal owner teardown and stale launch, owner loss at
commit, owner/mode/lease/file-gate denial. The actual preceding
loader rejects SYS42 in a test of the new application image. The
private functional reference reproduces the same design paths.

Next: actual file operation and filename/handle binding, app-produced
typed request and grant-managed transaction/receipt, independent
trusted boot/mount and deployed HPS supervisor. File transfer and media
cannot be considered qualified based on a private copied payload.

Seven compiling omissions rejected. All 1,690 loader regression cases,
240 accepted and seven START events retained the same state/frame data
with 568 precise IRQs; cold invocation +11 retires, START +16 retires.
Six normal dispatcher frames and counters were unchanged (relocated PC
excluded). See atlas_atx3_file_stage_tests_v1.json for machine results.

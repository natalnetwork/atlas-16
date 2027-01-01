# DOS2cg3c2c — checked bridge register evidence, not physical reset proof

Pinned official MiSTer-v5.15 source 5fcfae36975b217f6ab82b501065f3b13173ae15
has the original bridge drivers whose status caveats were audited in
`atlas_hps_bridge_provenance_v1.md`. This increment adds a source-only
target patch and a narrow, read-only owner/query API; it must not
enable/disable any bridge or claim a controller is physically drained.

1. Define a typed readback separated from any permission. HPS bridges:
   raw reset-control return value (0/1 or error), remap mask and
   advisory driver-written shadow (possibly unknown), never turn this
   into a physical isolation assertion. Target reset simple driver
   has active/status polarity differences, which must be qualified
   on actual hardware. FPGA→SDRAM: exact saved and currently read
   handoff masks and all 14 FPGA port reset-not bits. Error/zero/
   unexpected mask, partial or extra enabled ports must not be confused
   with complete disabled or exact expected enabled register values.
2. Use exact source SHA-256 checks to patch the separately staged
   target kernel. Check regmap reads and validate handoff before
   registering F2SDRAM bridge, never set a mask guessed from a file.
   Prevent a failed bridge get from replacing the successful owner's
   info pointer; suppress alternate sysfs bind/unbind for these three
   dedicated driver classes. The protected DT must not pass automatic
   bridge-enable settings at probe, since preexisting traffic has not
   been proved drained.
3. Add a dedicated-worker read-only bridge lease helper, acquiring the
   four exact DT nodes in fixed order via real FPGA bridge APIs, retaining
   references until same-worker release. Use only actual driver
   witnesses, validate the independent boot handoff pin and report
   register values; no enable/disable, arbitrary MMIO or physical
   authorization. No automatic probe or invocation.
4. Exhaustive portable mask/role tests and mutants, pinned-source
   patch validation and actual target ARM compilation. Actual protected
   boot profile, reset request/acknowledgment, independently latched
   loss, all-master drain, watchdog and bounded bus access are still
   required. No bridge or FPGA action on real hardware.

## Verified actual target source

The exact source patch was validated on the pinned target source; all
six inspected bridge/manager/reset source input hashes must match
before any edit. Eight source patch groups pass, including duplicate
patch and mutation/rejection of each input without writing any output.
Changes add checked raw readback to both actual bridge drivers, refuse
unverified zero/out-of-range boot port masks, check handoff/read errors,
disambiguate partial/extra ports, move bridge image info assignment
after successful exclusive get, suppress manual driver bind/unbind
attributes, and reject automatic bridge-enable properties at probe.
The same-worker helper acquires unique exact DT bridge nodes, keeps
references, checks actual driver identity and observed handoff against
a separately supplied pin; it performs **no enable/disable or reset
operation**. All outputs are register observations only. In the actual
target reset driver, the reset-control status uses a configured
status-active-low convention distinct from the update path. This
must not be treated as proof of physical assertion, nor does the L3
write shadow prove remap/isolation.

49,175 portable register-evidence checks (all 16,384 port combinations
for each of three independent pinned masks), 19 compiled defects caught.
Three previous actual target bridge/manager source paths and readback
helper compiled with ARM GCC and were linked into the full
5.15.1-Atlas16-protected vmlinux/zImage. See
`atlas_hps_protected_target_build_v1.json`. Actual target DTB derives
a candidate where all bridge drivers are declared, but the DDR owner
is disabled and no preloader handoff mask is assumed. The actual board
provider has still not been registered, and physical drain/reset/loss/
watchdog, target generated Qsys and fitted image remain open.

## R8 least-privilege bridge observation scope

The actual R8 QTS declares exactly 0x1ff F2SDRAM port bits. In the
product path only lightweight HPS-to-FPGA and those nine SDRAM
port bits are needed; keep full HPS-to-FPGA and FPGA-to-HPS reset.
A separate R8 classifier distinguishes all-isolated register bits,
LW-only bootstrap bits (DDR still isolated), and LW-plus-exact-DDR
bits. Any partial or extraneous SDRAM mask, unexpected full-bridge
release or inconsistent shadow is Other; missing/changed map and
invalid inventory are Invalid. For LW-open it requires the exact
known remap shadow. The shadow is still not a real L3 readback.
Register observations alone cannot prove safe access, continuity,
clock availability, reset/drain, or cold-power provenance.

Exhaustive 131,076 combinations and 49,175 original observation
checks pass; actual ARM built-in compile against pinned 5.15.1
passes. This is classification only, not physical action, grant
or provider registration.

## R8 ordered bridge transition source candidate

The next source-only adapter now provides the ordered transition
policy: isolated -> lightweight only -> lightweight plus nine
F2SDRAM ports; close in the reverse order. Full HPS-to-FPGA and
FPGA-to-HPS are never released by the adapter. Before each
transition, independently qualified owner, exact image, map,
clock, continuity, independent fail-safe, CPU hold, closed
admission and actual LW/DDR drain facts are mandatory; the raw
bridge snapshot alone cannot supply any of those facts.

The portable state machine refuses jumps, missing witnesses and
unknown register states. It verifies the expected post-state;
an effect failure or loss/contradiction fences admission without
retry or blind reset. Releasing ownership requires the isolated
state again and re-observation; fenced withdrawal remains separately
qualified. The kernel-only adapter calls the pinned Linux driver's
actual enable/disable API for only the two necessary bridges.
No provider registers, no caller is enabled, and no physical
scope action occurs. Actual hardware independent witness functions
and safe out-of-band revoke remain mandatory and unimplemented.

Host tests verify all ordered steps, every missing witness, stale
post-state, unexpected state, loss after effect, repeated begin,
effect failures and no replay. Actual ARM built-in object compile
retains fpga_bridge_enable/disable and the new policy calls; no
mapping or platform-driver auto-registration added.

### R8 exact register-window lease (source only)

After separate qualification, the built-in board worker can claim only the
five fitted QMR3 resources. The kernel wrapper validates the actual complete
platform descriptor set and pinned QMR3 hash/profile 5 before mapping. The
portable lease normalizes by port ID and requires exact base/span pairs; any
missing, duplicate, wrong or extra aperture is refused. A single owner holds
its device/task references, requests each memory region before mapping it and
reverses the exact sequence on failure. No MMIO load/store occurs in the
adapter. Re-evaluation of the independent eligibility witness surrounds
acquisition and precedes teardown; an unqualified close holds the lease rather
than dropping it. No automatic platform binding or physical caller exists.
The module build remains inert. No access to DDR or service admission follows
from this resource ownership step.

Host tests cover all ten reserve/map failure positions, both eligibility
failure points, malformed resource sets, reordered descriptors, and repeated
open/close refusal. The actual ARM built-in object retained Linux region and
mapping APIs, QMR3 validation and lease calls; no registration or register
I/O symbol was present. Physical correctness of eligibility/continuity and
teardown must still be independently qualified.

### R5 boot passed; optional post-kernel observer source

The first physical R5 boot reaches the isolated init process with two
U-Boot register observations matching prior expectations. To separate
bootloader-time evidence from kernel-owned state, an explicitly opt-in
`ATLAS16_ISOLATION_BOOT_OBSERVER` diagnostic kernel option now builds a
one-shot worker after bridge probes. It refuses missing, disabled,
ambiguous or auto-enable nodes, acquires the existing exclusive bridge
references for the four exact compatible roles, observes raw statuses
and the independently pinned 0x1ff handoff, classifies them with the
existing R8 contract, then releases references. It never starts a
bridge transition session or touches a fabric window, never registers
an Atlas device, and never configures the FPGA. Timeout is reported
rather than retrying or forcing release. Default configurations reject
an unexpected observer option. Existing source-only QSR1 companion
files are explicitly excluded from the five-window kernel stage.

The staged pinned ARM 5.15 kernel objects compiled with the explicit
option. The observer object's symbol table contains acquire/snapshot/
release and classifier, no bridge enable/disable, fabric map, FPGA load
or transport registration calls. The config/staging tests passed 107
negative groups. No new linked boot image or physical observer result
exists yet; no provider access is authorized.

### R6 physical post-probe observation (2027-01-01)
The 128-GB SDXC card boots the pinned isolated Linux successfully using the four byte-identical R5 SPL copies and the re-pinned R6 U-Boot. Image SHA-256 `0fada4a3ea06f2860d2d91074b67714bc3f8d0e5a3fcc26291da4e83b6b77ae1`; R6 UART SHA-256 `a59b8bb38349ceeb3cb360ff512e084d68ec3f93cf2091406aa5da4fed00beef`. Both bootloader observations returned bridge-reset bits `0x7`, F2SDRAM port bits zero and handoff `7/1/0x1ff`. Linux registered all four bridges; the observer returned roles 1–3 with `flags=1, reset=0`, and role 4 with `flags=0xc, handoff=0x1ff` and ports zero. The classifier returned `-EIO, scope=OTHER` and refused admission. No FPGA image was loaded.

The pinned SoCFPGA reset driver sets `status_active_low=true` while the simple reset writer uses active-high reset assertion. Therefore `reset_control_status()` can report zero when the raw bridge register bit is one. The source inspection is a concrete polarity hypothesis, not physical proof of reset release or isolation. Next measure the actual bridge reset register through the existing reset controller mapping and compare to the API; do not invert all reset statuses, alter bridge state or admit the provider based on the R6 result.

### R7 narrow raw-register witness
The pinned `altr,rst-mgr` node is at `0xffd05000`, length `0x1000`, with `altr,modrst-offset=0x10`. Reset IDs 96/97/98 denote H2F/LW/F2H, so BRGMODRST is at `0xffd0501c` (the same register U-Boot read). The target driver's active-high assertion and active-low status interpretation are independent. R7 uses the already held exclusive reset handle and the existing reset-simple mapping; checks the exact provider, identity, mapping metadata and status configuration; performs a read under its lock; compares against API status before and after; and refuses any disagreement. No reset API behavior, bridge state, FPGA load or new mapping changes. The target readback reports the physical register bit instead of the generic inverted status. A new UART validator requires exactly two ordered groups of 97/96/98 raw samples, `reg & 7 == 7`, `bit=1`, `api=0`, before the four post-probe rows. This diagnostic remains isolated, not a provider authorization.

### R7 physical result (2027-01-01)
Independent strict replay of the actual 21,607-byte UART capture (SHA-256 `aa31598501b65cc79e6a76c6de767c230084dcbc51caa8ac373ca40b79586c12`) passes with no issues. On the 128-GB SDXC card all six raw samples in two groups report register `0x00000007`, raw bit 1 and generic API 0. The four bridge rows are isolated, all F2SDRAM port bits zero, expected handoff `0x1ff`; kernel result `0`, scope `2`. Both U-Boot isolation observations also remain correct. This confirms the R6 discrepancy was the inverted status interpretation, not evidence of a released bridge. R7 image SHA-256 `275073dd2778de34e997092d1cc584ff24b59d5ff27aefadec0ad70f6a1ffdce`, exact SD readback. The previously successful R5 SPL copies are unchanged. This closes the physical post-probe register-observation gate. No FPGA was loaded; independent continuity, clock, drain, board ownership, provider admission and full RC1 are still not established by these observations.

### Next isolated manager observation (source candidate)
The one-shot isolated kernel worker can optionally retain the same four verified bridge references while acquiring the exact Cyclone V manager with the already verified R8 raw-image pin (`dc9f3afe2dfcb1fe830311699734a0709f2b771b807b604830dabadbc234754f`, 7,007,204 bytes). The manager observation is separately opt-in and remains disabled by default. It validates actual manager driver identity, held manager mutex and the exact two DT resources (`0xff706000/0x1000`, `0xffb90000/4`), reads STAT/CTL/MON through the existing mapped manager driver, and brackets two snapshots with independent bridge observations. The passive classifier distinguishes stable powered/reset, configuration-wait, operating register bits, no power and unknown; it treats ambiguous/changed samples, unsupported MSEL fields, configuration write active and error bits as unknown. Operating bits do not attest image identity. The code never invokes manager programming, bridge enable/disable, provider registration, or fabric MMIO, and returns the references to their original owner. 41 classifier cases, explicit opt-in config checks, four source-pin cases and ten UART negatives; the actual ARM object has the expected exclusive acquire/read/release and monitor register load. This step does not authorize configuration or physical provider admission.

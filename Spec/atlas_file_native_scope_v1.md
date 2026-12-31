# DOS2ad: native file owner and scope from retired CPU writes

## Contract and motivation

The real-CPU test has previously derived ownership from direct
observation of testbench RAM. This source-only component independently
mirrors the actual retired writes to the small privileged kernel
record of the pinned DOS2aa ROM. It receives **no** testbench
`calling`, typed job enable or host-offered scope bit. No raw memory
access, grant publication, transport command or physical address is
created by this component.

External assumptions remain explicit: an authenticated exact ROM
image (matching the SHA-256 below) must be established through the
trusted loader, `rom_trusted` must be a coherent CPU-domain qualifier
not writable by the guest, and these CPU-local privileged RAM words
must have no other unobserved writer. This is not a security claim
for arbitrary machine-code ROMs, an unverified loader or DMA writes
to CPU-local kernel RAM. The HPS still must authenticate its own boot,
lease and mount witness and independently match the native owner.

## Derived values and exact register map

Mirror only CPU-domain retired memory writes outside the bank window.
Reset, CPU reset, untrusted ROM or classic mode clears the values and
masks every output. The native owner is valid only after all observed
fields agree; the independent HPS expected owner must match to enable
file access. Non-retiring or bank-owned writes never set a mirror.

| RAM word(s) | Meaning |
|---|---|
| 3521, 3254 | Native phase 2 and committed storage grant 1 |
| 3527, 3610, 3611 | Authorized, active and high-water owner; equal and nonzero |
| 3529, 2805 | Authorized/current mode; equal 1 or 2 |
| 9926 | Overlap exclusion (zero required) |
| 3526, 3525, 3524 | Bank gate, event role, saved selector |
| 3640, 3653, 3654, 3659 | Committed marker, type, job, native transaction state |
| 3616, 3617 | Native ARM/result for bounded pending wait |

Service scope: current matched owner, no IRQ, gate 6/event 12, overlay
page 5/file window. Initial read-only echo requires type 2 or 5,
prepared marker3/job1, gate9/event17, transaction state0 and exact
ROM page7 PC range. Continuation requires transaction state1/type5
or 6 (event18), or type6/event21. The PC range is exclusive at the
end, with selectors matched. Pending wait requires exact common
pending PC, valid owner, gate6/event12, ARM1/result4 and saved selector
matching selected page. In IRQ the service/echo/wait scope is denied;
the independently witnessed owner need not be lost just because an
interrupt is being serviced.

The committed machine-readable profile is generated from the exact
native ROM via `Tools/test_atlas_file_native_scope.py`. Do not reuse
the parameter values for another ROM image. Real board integration must
also protect ROM loading and the CPU-local RAM from unintended writers.

## Acceptance

1. Directed real RTL model includes nonretired/banked writes, wrong
   HPS owner, mode mismatch, overlap, IRQ, invalid page/PC/role/marker,
   local reset and untrusted image. Compiling negative mutations of
   each security check are rejected.
2. Actual native CPU, ROM overlay, AFSB + AFGE and trusted C peer on
   synthetic file images use the independently mirrored scope rather
   than testbench RAM and grant enable. Independent testbench observation
   of real retired memory/PC is compared against the mirrored scope.
3. No change to ROM or default profile. Board privilege, physical HPS
   boot/lease and mount witness, actual Linux daemon/SD/USB/FAT32 remain
   separate acceptance steps.

## Verified evidence

ROM SHA-256 `9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b`,
native scope RTL SHA-256
`224a73f49a1cf5456e368c23aa1106e44493a1f562466d613adc3dec417a0e04`.
32 directed checks, 13 compiling mutations rejected. Exact ROM PC
parameters: initial echo 27695..27780 (exclusive end), subsequent
echo 29192..29300 (exclusive), common pending PC 21091.
Machine-readable ROM/label profile provided separately.

Eight actual native HPS/C and synthetic-file integration cases (34
exact wire exchanges) use the independently mirrored scope rather
than the prior direct testbench gate. Independently compare actual
retired CPU/PC observation to that derived mirror with 8,219,859
checks; all eight match the earlier same workload result and model
retirement count exactly. Includes maximum 1,020-byte save, abort,
corrupt COMMIT, actual AFGE stop between blocks, verified BLOCKED_WRITE
and READ_TIMEOUT and actual application status queries. No physical
media, no direct fixture grant offer, but the external HPS owner,
boot/lease and trusted-ROM/mount proof remain fixture inputs.

Generic Yosys/ABC LUT6 result: 178 LUT/272 FF, zero SCC and no check
errors for this source-only monitor with pinned PC parameters; no
Cyclone V fit/timing claim. Existing AFSB+AFGE composition unchanged.
The next board integration must explicitly establish trusted exact
ROM and native RAM exclusive ownership, and provide privileged
ordered HPS register access and the actual mount witness.
Representative prior fixture-only native stream also re-run with the
new witness option disabled; report is byte-identical to earlier
DOS2aa/AC regression.

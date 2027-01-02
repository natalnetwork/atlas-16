# OfficeIngest1: private bounded executable witness and typed projection

Status: **host-reference/ARM-emulation experiment**. Not a deployed HPS
service, guest ABI, native SAVE command, storage authorization or hardware
acceptance.

OfficeStateN1 demonstrated exact native executable identity and a fixed
read-only projection while the app is quiescent. Its standalone exact
proof occupies 8,162 / 8,268 / 8,322 ROM words for Sheet01, DB01 and DB02,
respectively, so it cannot simply be added to the existing ROM overlays.
The alternative is to send a fixed private witness to a trusted provider
and perform exact hash/semantic validation in software on the HPS.

## Fixed profiles and stream
| Profile | Code bytes | State bytes | Total bytes |
| --- | ---: | ---: | ---: |
| Sheet01 | 4088 | 260 | 4348 |
| DB01 | 4088 | 286 | 4374 |
| DB02 | 4096 | 298 | 4394 |

The trusted provider chooses the profile, not the guest. An existing
owner/boot/lease and generation receipt is required at open and checked
on every operation. The receiver requires exact ascending offsets, chunks
of 1–512 bytes, and full code then state, with no caller-supplied RAM
addresses. No raw witness bytes can be read through this interface.
Partial seal is refused without advancing state. A final invalid witness
revokes the capture; stale scope is sticky. The raw buffer is cleansed
on seal or revoke/close. A successful seal returns only the existing
canonical typed ASH1/ADB1 snapshot ticket, length and digest; repeated
seal is idempotent. Release revokes the handle. The existing file-write
grant/transaction protocol remains separate.

## Trust boundary / next gate
The receiver assumes independently authenticated immutable code and a
coherent, exclusive state projection from the provider. Copying bytes
from an arbitrary guest buffer does not establish that identity.
A production native sender must prove fixed profile/address mapping,
owner/version/window-bank stability and exclusive capture across the
complete stream, avoid raw export, and atomically invalidate partial
streams on loss of authority. No live FPGA/MMIO or external media
operations have been performed.

## Evidence
Three actual native RTL code/state fixture streams, 42 irregular ordered
chunks, rejected corruption of code/state, stale scope, incorrect offsets
and replay. Cross-compiled Cortex-A9 executable under QEMU returned exact
canonical typed outputs matching x86 and Python. The actual RTL streams
were also passed into the C durable file fixture; x86/ARM wire output
was byte-identical for 33 frames. Six compiling weakenings of ingress
checks were rejected. The test fixture exercises regular-file images only.

## OfficeSliceN1 isolated ROM size experiment
A compile-time fixed profile and fixture-authorized logical word offset
select at most 256 words from the actual native loader's split image
and a supplied frozen projection. The first 70 logical state words
are generated as zero, even when the supplied staging contains poison;
the final short chunk clears all unused words. No arbitrary address
input. Busy staging is untouched and withdrawn loader-valid prevents
reading. The test CPU observes sequential bounded source reads and
rejects unrelated reads/writes.

| Profile | Slice cases | Bounded reads | Isolated routine words |
| --- | ---: | ---: | ---: |
| Sheet01 | 21 | 3114 | 128 |
| DB01 | 21 | 3179 | 128 |
| DB02 | 20 | 3134 | 128 |

Actual synchronous CPU RTL performs the real split loader before the
slice tests. State staging uses actual frozen projection fixture bytes
from OfficeStateN1, with discarded/scratch words poisoned. Busy and
loader-revoked cases are additional per-profile tests. This is a
copy-primitive size experiment, **not** equivalent to the exact identity
proof by itself; safe integration still requires the full freeze,
ACK/session gate and whole witness HPS validation. The primitive is
not linked into the production ROM.

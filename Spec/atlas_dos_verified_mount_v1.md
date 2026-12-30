# DOS1f2 — verified host mount evidence, native lookup revalidation

An isolated functional-emulator candidate, not an actual native AtlasDOS
lease, production SDK, hardware transport or writable filesystem. The
physical instruction image remains byte-identical to DOS1f0
(57,344 words, SHA-256
`857489a432e60136100c9aa343aac6b8f13ae3440df7eaf4766514518b537047`).
The DOS1f1 adapter is unchanged and separately reproducible. DOS1f2 adds
a host-only observer to the pinned DOS1f1 HTML
`8f7d5cb5852e3c72dac4850078f3ec101408e59139e3284b6a707d1cbb5c3d49`;
the new exact HTML SHA-256 is
`1e3e8b4d60589f2b6de753ef3c60b242542f1383af17254d63920ffdcfe6f8a5`.
Label map pin `d3e96475a9172188c71b4e35d41d53256cff79e24a81a3e4f0954d2a30384608`.
The original four-page SDK is not silently modified.

## One private byte copy, two distinct proofs

A verified **content receipt** from the DOS1f1 immutable media owner
proves an independent expected digest for that exact private byte
copy and generation. It does not prove a filesystem mount or
authorize a native record. Reusing an old receipt after remount is
wrong even if the image bytes are identical.

The new [AtlasVerifiedMountMedia](../Software/simulator/atlas_verified_mount.js)
encapsulates the original owner. Two approaches were evaluated:
pause the actual emulated CPU during each remount until a new
asynchronous hash can be computed, or consume a one-use explicit
host arm for the already verified **same immutable private copy**.
The second is narrower: the trusted host can prove the underlying
copy has not changed because only the encapsulated owner can replace
it; the actual native mount still creates a fresh token. No normal
mount inherits or silently generates authority. The old ordinary
content receipt becomes invalid, as before. The arm is consumed on
the actual mount, not a second or failed one, and only a fully
observed native mount can issue a **mount evidence receipt**. The
old receipt object cannot be copied or replayed.

An explicit arm (exact current opaque content receipt) is accepted
only in the trusted functional host with supported profile,
quiescent sector transport and idle shell. The actual SHELL_MOUNT
request precedes FS_HEADER_BEGIN, with the same completed response
counter and no active parser or sector request. Invalid or duplicate
arm, wrong provider/pin, superseded hash, reset, replacement,
retirement, missing shell request or pending/failed storage cancels
evidence. The wrapper parses a private snapshot synchronously before
the actual rotate; rotate does **not** replace bytes. The new
per-mount stage captures the new token and only the independent
verified digest and canonical metadata from that exact copy.

```mermaid
flowchart TD
 A["Independent SHA pin / same private image"] --> B["Explicit one-use arm"]
 B --> C["Actual shell MOUNT + new generation"]
 C --> D["Header + all directory READs and validated records"]
 D --> E["Native success + completed response"]
 E --> F["Opaque host mount receipt"]
 F --> G["LOOKUP: suspend, revalidate, restore only on match"]
 C -->|Invalid / pending| H["Withdraw evidence"]
 G -->|Mismatch or failure| H
```

This model trusts the embedding host, crypto implementation, exact
ROM and source hooks. It is not a sandbox against malicious browser
extensions, direct arbitrary JS/CPU state tampering or external DMA.
The demo and normal SDK never automatically arm the new API. This
source does not expose a guest-visible lease field or write permission.

## Independent metadata validator and observed native path

The independent bounded JavaScript validator accepts only canonical
AtlasFS v1 header and directory metadata: exact media length,
reserved/checksum words, directory extent and number of records,
sorted canonical uppercase ASCII names, zero name padding and unused
entries, contiguous bounded extents and exact sector counts. It
decodes the 16-word records independently from the guest parser.
The metadata validator inspects **no file payload fields** (the immutable full-image copy and SHA cover all bytes); a correct image digest does not mean
the per-file checksum and padding are semantically valid. The
separate actual native file reader must still check payload before
exposing it.

The [pinned adapter](../Tools/package_atlas_dos_mount_candidate.py)
observes actual functional guest CPU steps at these common
ROM addresses; unexpected ROM or label map is refused at packaging.

| Hook | PC | Required evidence |
|---|---:|---|
| SHELL_MOUNT | 6163 | Actual shell request, idle, one-use arm |
| FS_HEADER_BEGIN | 1337 | New token, no outstanding transfer, same request counter |
| DOS1D_CALL_ENTRY | 22834 | All 16 raw words of actual validated directory slot, exact order and pointer |
| DOS1D_CALL_VERIFY | 22846 | Header, cache pointer/count and all 9 name-cache words per record, exact READ/entry sequence |
| SHELL_MOUNT_OK | 6730 | Status8, mounted1, native state4, same completion counter |
| SHELL_OUTPUT_DONE | 5712 | Native outcome6, same validated metadata |
| KEY_POLL | 969 | Completed shell state1, response count incremented exactly once |
| LOOKUP_BEGIN | 2267 | Existing current receipt, exact retained metadata, actual lookup request |
| LOOKUP_RESULT | 2339 | Complete validated directory re-scan |
| CONSOLE_STEP | 2616 | Actual lookup terminal status9 or10 and independently checked result |
| DIR_FAIL / FAIL / SHELL_MOUNT_ERROR / SHELL_APP_QUARANTINE | 2237 / 903 / 6246 / 20935 | Withdraw evidence |

The actual storage device reads through the original private provider.
During an authorized mount, exactly LBA0 followed by directory LBAs
1..count are required; during lookup exactly directory LBAs1..count
(no new header), in order, and all entry words must agree with the
host's independently parsed metadata. Each record hook checks pointer
3840 + 16*(index mod16) and sequential count. The observed legacy
name cache at RAM6912 (9 name words per entry), header RAM45..49,
RAM244/245, parser/sector idle, status and mount marker must all agree.
Use dense exact comparison, not hash alone or sparse arrays. Data
corruption or malformed result may leave legacy shell behavior
unchanged; it can never create a trusted evidence receipt.

The normal actual LOOKUP path still revokes the existing native
protected snapshot (unchanged ROM). At the host level the old receipt
is suspended during actual revalidation. After its actual successful
terminal result—or a correctly validated no-match—the identical
opaque host receipt may be restored, never minted from a stale
legacy status. The query snapshot and raw LBA, sector count,
byte length and checksum result are compared against canonical
metadata, or must be all zero for certified no-match. The terminal
hook is CONSOLE_STEP before the shell queues another file read,
not a later KEY_POLL which may already have command4/state6.
Failed result, data read failure, mount/owner change, invalid
retained metadata, cancellation, malformed query or pending
transfer does not certify anything. Busy host access returns no
current receipt; later successful completion is checked before reuse.

The receipt is an opaque object bound to the current private
generation, pin and metadata count, exported metadata is a copy.
It is **only host evidence**: RAM3254 and native stage RAM3521
remain zero, and bank218 is never populated by these tests. No
public query/read SYS, physical grant, SD card access or persistent
write is added. A future native stage must have distinct staging
and publication authority, independently compare the actual
protected bank readback and lease, refuse query until host/driver
verification and preserve/revoke appropriately across real LOOKUP.

## Tests and cycle budgets

- Original 562 immutable media checks plus 102 explicit mount
  lifecycle/metadata/copy/phase checks. Thirteen compiling mutants
  rejected, including sparse-array bypass, wrong query, opaque
  receipt identity, duplicate arm, missing request, read sequence,
  record/cache/result/response checks and three real hook omissions.
- Independent Python full codec produces 45 vectors, 18 valid
  metadata cases and 27 invalid, including recomputed checksums,
  maximum 256 entries/16 directory sectors, empty directory, odd
  sizes and a separate deliberately damaged file payload with
  valid metadata. 17,585 checked metadata fields/vector assertions.
- Actual paired native SDK path: 8,521,471 functional guest
  retirements on each side, 44 real sector completions /
  11,264 little-endian word comparisons each; 336 actual native
  records inspected, one verified host mount and three completed
  lookups (font, executable, missing). Unchanged native owner,
  shell status and provider read-only data. Ordinary remount
  revokes proof.
- Actual paired empty/full/mixed/damaged-file boundaries, 43
  additional sectors / 11,008 words per side, 532 additional
  actual records inspected. The separately pinned image with
  valid metadata and invalid file padding returns native READ
  ERROR 13, revokes mount, publishes no data. Exact status,
  cycle/sector traces and no native lease; 87 sector completions
  / 22,272 words per side across all five paired scenarios.
  [Fixed functional ledger](atlas_dos_verified_mount_cycles_v1.json).
- Real actual alternate image, record/cache/result corruption,
  retained header tamper, malformed pinned volume, pending sector
  at mount, forced header without preceding request, repeated
  explicitly authorized mount and old CPU retirement all checked.
- Prior secondary native Writer 42,811,426 and BASIC 25,934,736
  instructions exactly equal on both builds; BASIC 1814 overlay
  changes/4596 selector writes. No change to native instructions
  or physical timing domain.
- Real offline Chromium: manual verified MOUNT and lookup, valid
  GUI launch/close/missing app, ordinary remount revoke, alternate
  selected image and actual TYPE, late file chooser cannot undo
  newer Demo/reset; no external traffic or page errors, native
  lease and stage stay disarmed.

## Reproduce

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk
python Tools/package_atlas_dos_media_candidate.py SDK32.zip FreeSans.ttf /tmp/dos-f2-base
python Tools/package_atlas_dos_mount_candidate.py SDK32.zip FreeSans.ttf /tmp/dos-f2-native
python Tools/test_atlas_mount_metadata.py /tmp/dos-f2-native/APPS32.IMG /tmp/dos-f2-native/ALT.IMG /tmp/dos-f2-vectors
node Software/simulator/test_verified_mount.cjs
node Software/simulator/test_dos1f2_mount.cjs /tmp/dos-f2-base/candidate.html /tmp/dos-f2-native/candidate.html /tmp/dos-f2-vectors
python Tools/test_atlas_verified_mount_mutations.py /tmp/dos-f2-base/candidate.html /tmp/dos-f2-native/candidate.html /tmp/dos-f2-vectors
python Tools/test_atlas_dos_media_regressions.py /tmp/dos-f2-base/candidate.html /tmp/dos-f2-native/candidate.html /tmp/dos-f2-native/APPS32.IMG
python Software/simulator/test_dos1f2_mount_browser.py /tmp/dos-f2-native/candidate.html /tmp/dos-f2-vectors --chromium /path/chromium-headless-shell
```

Native staging authority remains the next step, followed by checked
publication, private read and actual LOOKUP preservation. Physical
HPS/SD/FAT32 exchange and persistent writes remain separately gated.

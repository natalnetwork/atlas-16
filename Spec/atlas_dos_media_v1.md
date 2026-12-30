# DOS1f1 — immutable functional emulator media ownership

Source-only test candidate built from the pinned SDK32 and exact
DOS1f0 ROM. The loaded physical instruction image stays four-page
and byte-identical (SHA-256
`857489a432e60136100c9aa343aac6b8f13ae3440df7eaf4766514518b537047`).
No production SDK, new guest ABI, physical access, SD writes or
native snapshot lease (RAM3254 stays zero) is released.

## Trusted emulator boundary

The JavaScript emulator host is trusted, not arbitrary scripts,
guest memory, or externally supplied lease values. This is not a
sandbox against a malicious browser extension, developer console
or physical DMA. The media provider owns a **private copy** of the
bounded 512-byte-sector image (1..32767 sectors). SharedArrayBuffer
is refused using intrinsic buffer type checks. Export snapshots are
copies; retained caller bytes and exported bytes cannot change the
sector source. There are no provider write operations.

Each replacement, reset or actual native common mount entry
(FS_HEADER_BEGIN, audited PC 1337 for this exact ROM) creates a fresh
identity; the prior identity and content verification are invalidated.
IDs are monotonic within the JS module lifetime across CPU objects,
do not wrap, and cannot be substituted by a copied value. The
provider is retired when the UI creates a replacement CPU: stale host
references cannot read its media or step that CPU. Cold page reload
starts a new isolated lifetime and does not claim global identity.

A real READ at the existing emulated storage device captures the
current private token and the checked full LBA. At functional delayed
completion, it must read through the same provider identity. It makes
one independent 256-word little-endian line (no public data alias).
Backend errors complete without valid data. Busy or unacknowledged
replacement is refused; changing live media requires coordinated reset.
Cancel/reset invalidate pending completion, a forced pending mount
entry stops before beginning another mount. These are functional
emulator operations, not HPS/DMA cancellation proof.

An explicit independent lowercase SHA-256 pin can be checked using
the trusted host's Web Crypto implementation. Hash completion is
accepted only for the same generation **and** most recent verification
attempt. Bad pin, superseded attempt, remount, replacement or retirement
cannot yield a valid old receipt. Plain read-only current SDK operation
does not require or generate a receipt automatically. No receipt is
written into guest RAM or passed to a public syscall. The browser
file chooser uses a latest-selection token so a delayed file read
cannot undo a newer selection or reset.

Ordinary read-only executable LOOKUP and app launch do not change the
host media identity. This is necessary but **not sufficient** to preserve
the native protected metadata snapshot: the original DOS1d1 LOOKUP hook
still revokes that snapshot, and RAM3254 remains disarmed. Next verify
the actual native staged snapshot against a trusted provider-backed
generation and retained validated metadata across lookup; fail closed
on mismatched mount, owner, identity, record and pending transfer.
Do not pass guest-supplied generation as authority. A real HPS/SD or FAT
provider needs distinct physical ownership, drain and write safety.

## Reproduce

```sh
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/package_atlas_gui_reuse_candidate.py SDK32.zip FreeSans.ttf /tmp/dos-base --dos-cleanup
PYTHONPATH=Tools:Software/tools:Software/sdk python Tools/package_atlas_dos_media_candidate.py SDK32.zip FreeSans.ttf /tmp/dos-media
node Software/simulator/test_immutable_media.cjs
node Software/simulator/test_dos1f_media.cjs /tmp/dos-base/candidate.html /tmp/dos-media/candidate.html /tmp/dos-media/APPS32.IMG
python Tools/test_atlas_immutable_media_mutations.py /tmp/dos-base/candidate.html /tmp/dos-media/candidate.html /tmp/dos-media/APPS32.IMG
python Software/simulator/test_dos1f_media_browser.py /tmp/dos-media/candidate.html /tmp/dos-media/APPS32.IMG /tmp/dos-media/ALT.IMG --chromium /path/to/chromium
```

The packer additionally pins the SDK disk and ROM, reproduces an
alternate valid fixture adding MEDIA.TXT, and changes only the
test HTML adapter. Default checked-in release assets are not replaced.

Node: 562 standalone checks; six compiling provider mutants and a
real mount-hook mutant rejected by semantic assertions. Actual paired
CPU: 44 sector completions each, all 11264 little-endian words checked
per side against original image; eight cumulative checkpoints with
identical guest instructions, native owner and shell status, including
ordinary executable LOOKUP and remount. Total 8521471 guest retirements
on each side. Independent direct actual storage tests verify pending
mount guard, private LBA, cancel, busy/DONE replacement rejection,
reset, incorrect content pin, invalid LBA, stale old CPU retirement.
See [fixed fixture ledger](atlas_dos_media_cycles_v1.json).

Actual offline Chromium: auto/manual mount, native launch, different
image pin, stale asynchronous selection defeated, Demo/reset retires
the old CPU, no external traffic or page errors, no native lease.
Existing startup, native ATX3 lifecycle and Writer behavior also
verified separately. Functional guest instruction counts are **not**
synchronous hardware clocks or physical storage performance.

Secondary paired baseline/current budgets are fixed in the same
ledger: Writer 42811426 guest instructions, native BASIC 25934736
guest instructions (1814 overlay changes and 4596 gate writes),
identical on both candidates, with existing functional assertions.
Reproduce with
`python Tools/test_atlas_dos_media_regressions.py /tmp/dos-base/candidate.html /tmp/dos-media/candidate.html /tmp/dos-media/APPS32.IMG`.
The actual browser CASECHK test also passed native TEXT/GUI, keys,
button/F1, fresh typed APP, exported IMG copy and pixel oracle.

DOS1f2 follows with [verified host mount evidence](atlas_dos_verified_mount_v1.md):
explicit one-use arm of the same immutable private copy, fresh generation,
independent metadata and actual native response trace. Host proof is
suspended/revalidated across ordinary LOOKUP. No native lease is granted
and the original DOS1f1 adapter remains unchanged.

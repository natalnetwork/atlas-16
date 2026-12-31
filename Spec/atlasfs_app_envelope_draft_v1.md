# AtlasDOS public application envelope — design draft, not an assigned ABI

This draft addresses the next gap after DOS2q: the native dispatcher is now
reached from the real render-complete boundary, but a fixture still supplies
its typed request, boot/lease echo and initial owner proof. The public file
API must be built from real executable app data, not from externally injected
private RAM or a host/browser-only shortcut.

## Proposed staging model

1. An explicit candidate build permits a narrowly whitelisted file request
   service in the ATX3 loader and event interpreter. Ordinary executable
   versions and unknown service rejection remain byte-exact. No ID is
   assigned yet.
2. The app supplies only typed file arguments: a logical file name or
   handle, relative heap index, bounded byte count, operation and allowed
   flags. It cannot provide native pointers, boot IDs, leases, transaction
   IDs belonging to another app, raw frames, CRCs or MMIO addresses.
3. Validate source index and extent against the actual declared ATX3 heap,
   the current **work** bank, and unsigned byte/word boundaries, including
   odd tail and overflow. Copy a bounded request into a private, scrubbed
   Staging area, with the current event identity, owner/mode and verified
   application image identity. A second request in the same event fails;
   later app heap modifications cannot change the staged bytes.
4. Only after the event commits a valid YIELD and the selected frontend
   renders successfully may the existing render-boundary gate consume the
   staging marker. Failed VM instruction, stack error, render error,
   cancellation, mode change/exit, stale generation and owner loss revoke
   the staged request. No host write may happen during a speculative event.
5. The kernel acquires the native gate and trusted live HPS tuple, creates
   its own transaction/receipt binding, and keeps the private copy and
   owner ticket stable during the fixed pending wait. No other app
   callback runs during this period in the present cooperative candidate.
6. On validated result, publish a small application-facing status and typed
   data/receipt in a bounded new event or committed state transition.
   Never give the app a pointer to raw reply RAM or let it forge status.
   An uncertain commit is a separate error requiring independent recovery;
   never automatically submit again. Explicit RELEASE or ownership teardown
   clears private state; a new request must not inherit previous receipt.

## Test plan before public service allocation

- Real compiled ATX3 image through unchanged loader, actual event VM,
  state banks and render-completion path; actual Hack+ CPU, AFSB and native
  C store with known owner/lease. PC fixture may start at initial boot or
  verified loader boundary only; no staged request or continuation may be
  injected for the success test.
- Distinct payload bytes and odd tail; lower/upper declared heap bound,
  unsigned carry, zero/maximum length and wrong pointer/handle. Compare
  exact native wire data and independently persisted image.
- Mutate source after request staging; mutate inactive/committed bank,
  failed YIELD, bad renderer, repeated submission, owner/mode/lease change,
  stale receipt, prior file handle, denied transaction, lost completion,
  unread result, or attempted recursive caller. Assert zero undesired
  backend write and no previous valid state overwritten.
- Verify old application binaries/normal UI frame execution and retirement
  counts, normal KEY_POLL, and app-exit revocation. Common ROM has only
  46 words free after DOS2q; consider placing cold helpers in an existing
  overlay with checked fixed gate rather than adding a broad dispatch table.
- A public API is a separate gate from actual deployed trusted boot/mount,
  remount, physical read/write/eject and power-loss FAT32/USB qualification.

No part of this draft is represented as an implemented public service.

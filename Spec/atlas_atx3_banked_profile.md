# M5-APP2e — candidate banked native ATX3 workspace

The isolated ATX3 core cannot coexist with console/font/directory
cache, monitor and native graphics using its current RAM placement.
This opt-in candidate relocates the proven core without replacing
existing hardware or shared widget routines. It is not yet attached to
the combined OS shell, and not a board release.

## Local RAM layout (word addresses, proposed combined profile only)

- 256..2367 work state (64 locals + 2048 application words).
  Existing downstream stack reservation is exclusively owned by the
  ATX3 session; no parallel raw Hack/Jack execution or general stack use.
- 2368..2783 verified executable overflow segment (416 words).
- 2784..2793 loader control; 2800..2849 event controls; 2850..2913
  operand stack; 2914..2916 trusted saved bank/select-return/selector.
- 2917..3839 unallocated for renderer/launcher; 3840..4095 original
  sector buffer untouched; 4096..6143 original source staging untouched
  by VM. 14752..16383 verified executable first segment (1632 words),
  beyond existing monitor fixups. 1632+416=2048 words. Header resides
  in first segment; every 2-word instruction pair starts at even offset
  so no pair straddles the segment boundary. Loader validates full
  source before copying precisely the verified word count to both
  segments. Invalid input never modifies either copy. Source staging
  may subsequently be overwritten with no effect on execution.

## External word banks (candidate reservation, existing 4K-word window)

| Bank number (decimal) | External word range | Purpose |
|---|---|---|
| 208 | 0xD0000..0xD0FFF | committed state A (64 locals + up to 2048 words) |
| 209 | 0xD1000..0xD1FFF | committed state B |
| 210 | 0xD2000..0xD2FFF | frame A (3764 words max) |
| 211 | 0xD3000..0xD3FFF | frame B |

Beyond native RGB332 surfaces and cursor bank 192. Candidate reservation
is for the combined graphics/ATX3 profile only, not a general allocator
or new MMIO. All device DMA/physical owners must continue to be isolated
from these banks. No permission to use HPS memory outside the exclusive
128 MiB guarded region. Existing BANK_CTRL 0x6430 and window 0x7000..0x7FFF.
Trusted boot profile marker RAM20=2 is required; classic rejected before
window access. Save and restore full BANK_CTRL incl WP; every selection
is read back before using aperture. Untrusted program never supplies a
bank selector or direct native address. Select active banks WP for reads.

At event start copy committed state into local work RAM, or zero on
START. Select inactive frame bank and execute native interpreter using
local validated code/working state and direct RAM frame aperture. ACTION
scans prior committed GUI frame read-only. On successful empty-stack
sealed YIELD, copy local state into inactive committed state bank, restore
original bank selector, then publish paired state+frame selector and mode.
Fault status returns without changing committed selector/mode/banks and
restores selector. A partial inactive bank is never published. Hardware
bus fault is pre-existing fail-stop, not a resumable error guarantee.
The renderer, once integrated, must read published frame while owning
selector and restore it; no application state or code may alias it.

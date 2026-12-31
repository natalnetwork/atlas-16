# AES2d – first native Calc application window boundary

The verified AES2b/c object model is a separate proof. Bind the real Atlas
desktop's Calc app incrementally: first establish checked client coordinates
and titlebar event separation in the actual launcher/render/present lifecycle.
This foundation uses a fixed trusted initial geometry, not yet a persistent
Window descriptor or the movable/resizable/maximizable implementation.

- Only the verified desktop-origin ordinal 3 (Calc), native GUI context
  and ordinary frame (not the F2 modal) use the envelope.
- Window outer rectangle [200,640) × [80,340), client [204,636) × [104,336).
  Labels and buttons retain original local positions, sizes, data and
  actions. Validate nonnegative bounded local geometry before adding origin;
  reject viewports and reserved action 32767 in this limited first profile.
  Validate label length and conservative extent, clip actual glyphs at
  client boundary; button glyphs keep existing clipping.
- Render frame/chrome only on the already selected inactive surface,
  after full copied frame validation. Preserve renderer bank restore and
  existing PRESENT receipt. Native titlebar close hit must be within its
  half-open rectangle, use the same coherent press/release logic as app
  buttons, and run existing owner-revoke/return-to-desktop path, not send a
  guest button event. No close icon in contexts without this functionality.
- Existing terminal/files errors, Editor/Writer, modal and CLI RUNGUI
  remain unchanged. No writes to application frames or disks. Explicit
  F1 frontend switches remain supported.
- Next: replace fixed trusted geometry with the protected AES2c Window
  descriptor and native capture; then reflow Editor/Writer and MenuBar.
- Verification: actual pinned IR2 candidate, guest pixel and click
  regression, malformed native record cases, existing desktop/boot/modal
  regressions, and actual offline browser. No FPGA or public ABI claim.

## Verification and integration correction
- Exact IR2 ROM SHA256 `b6100975c8ae8155be87f62418739db59fe339fccc5ffd1166276554c02b6904`,
  HTML SHA256 `897f5b9e5af84011428dff42b6ab059670ec97184cc3a01c77cad0fdd6ed354d`;
  common 23991/24576, 585 free. No new RAM allocations.
- F2 initially tripped the real modal failstop: 3724 is cleared after
  modal drawing, but phase3706=2 still lends the inactive app frame to
  the modal pointer. Exclude that active modal phase as well; phase3
  restoration must translate the actual app. Actual browser red/green
  and executable mutation reproduce this subtle boundary.
- Native window X uses the existing confirmed coherent pointer release;
  [614,636)x[84,100). No ambiguous guest action.
- Native CPU/IR2 3186 record +1737 hit cases,2,231,058 checks. 15 invalid
  copied frame records plus one injected chrome fill fault; five
  executable mutations rejected. Browser direct/extracted 12 exact
  frame hashes including real +/- and F2/F1 restore. 24 native desktop
  launch variants,22 boot cases, ordinary F2 and owner regressions.
- See `atlas_aes_calc_client_cycles_v1.json` for actual counters (guest
  and logical RTL clocks, not physical hardware timing).

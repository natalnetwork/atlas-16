# Desktop pointer input and window hit-testing (reference slice)

The existing Hack+ guest input ports are MOUSE_X 0x6440, MOUSE_Y
0x6441 and MOUSE_BTN 0x6442. Existing standalone input_daemon is
512×256 legacy geometry and accesses a separately selected bridge.
Do not reuse its raw MMIO or assume it has permission to access an
active protected HPS full-profile session. The new desktop uses logical
854×480, not HDMI physical 1280×720; map relative motion into that
rectangle with saturating arithmetic and preserve legacy profile.

Desktop regions are half-open coordinates shared with the drawn
window, icon and menu geometry. Pointer reference receives only logical
sample x,y,buttons (left bit0, right1, middle2, touch3, connected15).
Unknown bits, out-of-range or disconnected sample invalidates a pending
click; reconnect with button down must not click until release/repress.
Trigger a semantic region ID only on left press followed by release in
the same region; cancel on drag out, no autorepeat. No actual menu
action or process launch in this reference.

Future native integration: extend the protected single-owner
AtlasOS/HPS exchange, verify explicit input geometry and coherent
mouse samples across the three existing independently updated words.
Do not claim atomic coherence from separate reads/writes; define an
ordered publication protocol or explicit snapshot before enabling
clicks. Reject stale/revoked/foreign epochs, no direct /dev/mem writes.
Use the frame-tagged 16×16 sprite compositor for cursor rather than
drawing into the front. Sprite 0 is highest priority in current RTL;
allocate/validate tile memory separately before enabling it. Native
cursor updates must preserve display/other sprite and IRQ ownership,
disable cursor on disconnect, and be verified with real RTL video
read competition. This is a reference interaction contract, not an
implemented physical mouse driver.

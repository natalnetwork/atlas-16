# ATO2: explicit pinned host profile (M10-ROMBANK9d)

The existing `load_pinned(transport,image,manifest,expected_sha256,run=False)`
defaults to profile 4 and ATLAS-IR1/ATO1, capability `0x41544f31`.
The keyword-only `profile=8` specifically requests ATLAS-IR2/ATO2,
capability `0x41544f32`. Profile selection is never inferred from
manifest or endpoint, and the host never negotiates a fallback.
Image pin, extent, canonical manifest and exact profile are verified
before any transport read or mutation. Capability mismatch is read-only
and never causes HALT or a revoke command.

Typed status allows 0..8 pages and 0..90112 written words (verified
cannot exceed written) only for profile 8; legacy limits remain 4 and
57344. Exact phase, identity, extent, held state, digest and independent
word echoes must match. ATO2 passes full integer addresses 0..90111, with
no low-16-bit truncation. COMMIT remains held; explicit RUN requires a
matching acknowledgement and post-release state. After any failed
started load, revoke the external lease, confirm held/unpublished/drained
state or explicitly report unconfirmed revocation. Never retry a lost RUN.

The separate test-only `atlas_overlay2_cosim_top` binds the actual
eight-page store, transport, SHA and synchronous Hack CPU to fixture
RAM and selector only. Its C++ subprocess adapter is distinct from the
existing ATO1 adapter, with bounded 17-bit address, 4-bit count, strict
digest and 32-bit identity parsing. It has no physical bus, network
socket, device path, IRQ source or top wiring.

```sh
python Tools/test_atlas_overlay_host2.py
python Tools/test_atlas_overlay_host2.py --verilator /path/to/verilator
python Tools/test_atlas_overlay_host.py --verilator /path/to/verilator
```

Full fixture links eight page-specific routines with D-preserving gates.
It checks all 90112 actual readback addresses, held publication, eight
bank switches, eight page-marker matches, eight D-value matches, cleared
scratch and selected page zero. Faults include stale epoch at address
65536, forged readback at 90111, lost RUN ACK and implausible wide status.
An ignored external revoke must be reported as unconfirmed.

No physical-access authorization or eight-page device/SDK release.
The next transport stage is a separately qualified ATO2 register and
CDC envelope; no change to the default four-page top in this step.

## Evidence, 2026-12-30

Verilator 5.032: 22 rejected preflight cases; 942101 typed commands
through the isolated eight-page path, including four confirmed fault
revocations and one detected unconfirmed revocation (then manual
test cleanup). Exact 180227 commands for held complete publication
(2 × 90112 + 3); explicit RUN adds one. Native fixture after 1000
running clocks: 500 retires, 8 bank switches, marker masks 255/255,
scratch 0, selected page 0, no trap. These are fixture clocks, not
board timing. Regression: actual legacy top 344084 typed commands,
same three confirmed revocations, one detected unconfirmed, same
native signatures and IRQs. Existing IR2 image regression: 216 checks,
280 rejected cases and four pinned legacy image/manifest pairs.

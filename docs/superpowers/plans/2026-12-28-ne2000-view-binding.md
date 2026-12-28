# M6n2d3b actual NE2000 output view binding

Use the existing actual two-word-lane NIC and opt-in three view lanes
instead of duplicating the NIC. Preserve the direct typed profile by
default; in view mode only the consuming TX-byte view can acknowledge
a held byte. RX result and TX descriptor views are passive, both word
and all view drains participate in session admission. No bus mapping,
HPS gateway, network sockets, CDC or FPGA changes.

- Add parameterized full NIC fixture exercising all actual RX result,
  immutable TX descriptor/byte words, indexed read rejection, separate
  packet ACK, exact release and held response after source withdrawal.
- Make a same-edge guest STOP defeat consuming RELEASE. Prove legacy
  direct byte-ready cannot bypass the view. Test revoke, reset and
  session reopen, shared SRAM and guest IRQ using existing fixture.
- Bind the three exact-width views and retain the default path.
- Run both legacy and view profiles, independent view-lane and
  word-lane regressions, and deliberate wiring mutation cases.

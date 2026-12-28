# M6n2d4b real transport envelope composition

Use actual five-lane word/view NIC, enforce single shared transport-slot
ownership in its session drain. Default old interface remains unchanged.
A wrapper maps full fields by lane and ties legacy byte-ready low; only
registered host envelope requests can touch the word/view lanes.
No physical HPS address, CDC, sockets, board or guest API changes.

- Add actual guest I/O plus envelope fixture: configured RX, packet FCS and
  IRQ, 1514 immutable TX bytes and completion, keyed result lookup, held
  response blocks drain, same-edge STOP, revoke and fresh open.
- Verify test fails without composition; add wrapper and optional external
  drain input to common frontend, update old tests' explicit tie/mutations.
- Run actual fixture, binding mutations, generic memory shape, both direct
  NIC profiles and isolated envelope tests. Document remaining gates.

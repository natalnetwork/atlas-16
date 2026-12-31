# DOS2ar — Typed AFSM administrative port

This is an isolated source candidate for the previously missing board
supervisor. It uses a dedicated proposed HPS LW Avalon endpoint, not
AFSB, AFGE, ATB1/2 or a guest-writable register. The actual generated
Qsys subsystem and protected exclusive host driver are not yet
available; no physical access, fit or programming is authorized by
this source. The previous hardware and ROM profiles remain untouched.

- `Hardware/atlas_file_supervisor_mmio.sv`: staged, full-word typed
  commands with monotonic command ordering, one-time owner identities,
  bounded heartbeat, explicit STOP operations, independent actual
  board authority inputs and readback. A command acknowledgement
  means the request was published, not necessarily independently
  granted. Observe the actual live state and exact owner values.
- `Hardware/atlas_file_admin_window.sv`: separate same-clock conduit
  with Qsys reset export. No new board pins. Root/daemon/kernel trust
  is external; the relative port is not a cryptographic authenticator
  and will not isolate a malicious HPS root.
- `Tools/prepare_file_admin_profile.py`: derives a new opt-in source
  candidate from the previous source-only Qsys topology, checked
  against Stage A aperture evidence. AFSM relative offset 0x40880
  and span 128 bytes are **proposals**, not physical MMIO addresses.
  The existing 99 base Qsys bindings, prior file windows and the
  physical pin declarations are preserved. No board QSF, fit,
  programming file or device access is emitted.
- `Spec/atlas_file_supervisor_port_v1.md`: exact relative protocol.
  Default heartbeat limit is 250,000,000 SYSTEM clocks (5 seconds at
  the proposed 50 MHz). A real loader/client must service it while
  transferring the ROM and serving files. No post-expiry regrant.

In the existing board authority, the exact readback hash of the
90,112-word native image is still the pin. The AFSM cannot assert ROM
trust by writing a command. After RUN, the original independently
stopped and drained AFSB and AFGE ports must allow a new manager and
new owner. A successful readback of owner fields still does not
activate the native grant; the managed C service must check the
journal and exact original volume witness on both live ports.

The actual board-reset input to the provider is both original board
readiness and the new exported HPS/Qsys reset. Lost overlay lease,
verified RUN or board readiness withdraws the existing authority and
latches the local supervisor loss; field staging is not mutable while
a request is active. The port consumes well-formed denied commands,
does not retry them; incorrect sequence, invalid width, unknown
opcode or unauthorized register writes stop all authority.

## Verification so far

The actual AFSM RTL, actual admin conduit and existing board authority
run 259 independent bus/lifecycle checks, with 21 separately compiling
defects rejected. The test stimuli supply store/loader status but the
authority implementation itself is real. The separate source generator
checks Stage A topology and elaborates the real Atlas16 board shell
with a **synthetic** Qsys declaration, with no changed old physical
pins. The old profile remains independent.

The complete native Atlas16 top with the actual AFSM port, original
ROM loader and real overlay CDC lease was then simulated twice.
The ATB payload itself was injected at the **device side**, not yet
through the entire host CDC path. Both images were written and
read back (180,228 typed operations each). The pinned image retired
125 instructions and accepted independently observed management/owner
requests; a different but internally self-consistent image retired
zero. Total: 10,645,164 independent checks. No guest ROM changed.

The protected host-side client must consume the opaque managed plan
from DOS2aq; implement ordered bounded transactions with exact
readback, no guessed absolute mapping, no replay after uncertain
writes and explicit stop/drain. Then qualify the actual generated
Qsys inventory, clock/reset, driver exclusivity and physical board.

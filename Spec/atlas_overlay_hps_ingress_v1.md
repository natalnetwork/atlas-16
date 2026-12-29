# M10-ROMBANK8 — separate Platform Designer source profile

## Design and acceptance

The existing M10-ROMBANK7 CDC is reused without changing its Verilog or
the default board projects. Produce a **source-only** opt-in derivation
of the native-pointer protected HPS-DDR system. The separate system
name is `atlas_overlay_hps`; it is not a full board project and does
not supply a programming file.

Alternative A: put the register slave behind the existing pipelined
`mm_bridge_0`. That adds an avoidable buffering boundary in the
held-access protocol. Alternative B (chosen): route a separate slave
directly from the LW HPS master, outside the existing bridge's decoded
256 KiB range. The proposed **relative** address offset is 0x40000
and the span is 256 bytes (64 32-bit words). The checked-in Stage A
SOPCINFO provides the current existing bridge range and LW container.
The actual generated CPU-side maps must independently confirm the
location and absence of aliases. Do not assign a canonical physical
address or authorize a host MMIO transfer from source metadata.

The component uses the existing CDC as top-level, with a nonpipelined
Avalon-MM slave: word address 6 bits, byte enables 4, write/read data
32, held read/write and waitrequest. Completion is the host rising
edge with waitrequest low; read data is on that edge. No burst, no
posted write response, no readdatavalid. The AXI-to-Avalon fabric is
still vendor generated and must be checked as actually generated;
this source does not prove AXI completion behavior.

The `clock_sink` is the same `clk_0.clk` as the HPS LW interface.
Export the independent device clock as `overlay_device_clk`. Both
the external `clk_0.clk_reset` and HPS `h2f_reset` connect to the
CDC reset sink in this derivative; active-high assertion and
clock-synchronous release are the source contract. Platform Designer
must combine them and the generated HDL must be inspected. This
does NOT prove upstream transactions have been flushed, nor does it
create a trusted session from a bus request.

The device conduit carries only the relative 6-bit ATB1 access and
lease/session/drain observation, not DDR or the instruction-store
write port. A distinct supervisor conduit accepts the trusted
device-clock lease request; no software-controlled grant or automatic
grant is implemented. No physical target connection is included.
The eventual board integration must connect the same effective lease
to ATB1 and ATO1 and supply a separately proven coordinated reset
lifetime. No clock frequency, pin or physical timing margin is assumed.

## Evidence gates

1. Source derivative preserves HPS config, guarded DDR topology and
   native pointer component; old default source is unchanged. Check
   all new Qsys component port/attribute declarations against RTL.
2. Generated review checks exact direct route, word/byte units,
   span, no sibling overlap or alternate master aliases, both ARM
   maps mathematically derived from the generated LW container,
   clock and both reset sources, exact source/QIP references and
   named Verilog binding of the device, supervisor and host port
   signals. Unsupported or ambiguous generated styles fail review.
3. Actual AXI-to-Avalon behavior, reset/drain ancestry and timing
   must be verified with real generated outputs. The first two gates
   are not hardware permission. Explicit later opt-in fit/STA and
   DE10-Nano acceptance remain independent.

Vendor reference for nonpipelined waitrequest: [Avalon Interface
Specifications, section 3](https://cdrdv2-public.intel.com/667068/mnl_avalon_spec-683091-667068.pdf).
For combined resets: [Quartus Prime Standard Platform Designer,
Reset Polarity and Synchronization](https://docs.altera.com/r/docs/683364/18.1/quartus-prime-standard-edition-user-guide-platform-designer/reset-polarity-and-synchronization-in-platform-designer).

## Source and verifier evidence

An actual earlier, user-supplied Quartus 25.1 Standard R2 generated
HDL/SOPCINFO was re-reviewed read-only. Its 36 LW AXI signals and
HPS reset-controller wiring match the structural parser; the HPS
instance uses names such as h2f_lw_AWADDR, h2f_lw_axi_clk and
h2f_rst_n, distinct from the generated fabric interface names.
That actual old profile has no ATB1 ingress. The source avoids
setting waitrequestAllowance explicitly because the Standard 25.1
SOPCINFO does not emit it: the Avalon default is zero. When an
actual generated profile emits the property, any nonzero value is
rejected. All other nonpipelined properties are explicitly declared.
The separate source-only profile, synthetic generated review
(53 rejected defects) and deterministic portable source/reviewer
package pass. Both previously tested CDC clock ratios also pass
again, with 14,460,189 total checks and 262,158 typed replies.
No real new Qsys generation, AXI transaction acceptance or
board/STA proof is claimed.

The older actual generated R2 QIP contains 127 file references
(114 unique); its vendor HPS sequencer pre-sources are each
listed once as HPS_ISW_FILE and once as MISC_FILE. The reviewer
permits that observed pair alone, still requiring all paths to
stay inside the profile and every custom HDL source/top to be
referenced exactly once. Unexpected duplicates fail closed.

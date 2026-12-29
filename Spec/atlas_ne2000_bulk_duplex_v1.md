# M6n2d13c — optional synchronous combined bulk RX and ordinary TX
Keep the tested local sealed RX scheduler shared with the RX-only
configuration. Add an explicit opt-in parameter to select the
existing full-duplex NIC frontend with its real shared SRAM and
separate RX and TX guards. No second register bank or packet writer.
TX remains the actual per-byte snapshot protocol, not yet bulk.
All exposed TX requests and independently selected descriptor/byte
readers must match all three bound authority tags. Incorrect reader
must not observe metadata, bytes, fault or consume held byte.
Supervisor-only pending/ticket/abort are explicitly distinct from
ordinary TX traffic. RX and TX both quiesce at the same authority
fence; real accepted ownership and independent local drain/peer
proof remain required before any new session. Keep all existing
default Hardware profiles unchanged, no physical HPS address or CDC.
Verify both configurations through real guest registers, payload/FCS,
whole-SRAM oracle, overlapped TX copy and RX, immutable TX snapshot,
exact reader fences and simultaneous revocation/independent drains.

## Interface and limits

`ENABLE_TX=0` remains the default; all additional TX ports deny or
mask when disabled. `ENABLE_TX=1` selects the original
`atlas_ne2000_host_full_frontend`, not another NIC. The same scheduler
and 379x32 RX stage are shared in both elaborations. Source idle
deadline defaults to 4096; RX-only claim deadline 4096; the existing
full-duplex claim budget 8192 is retained (time for a maximum TX copy).
The separate authorized TX source has req_valid, op[1:0],
ticket[63:0], index[15:0] and completion_ok. Each carries lifetime,
lease and session[63:0]; a wrong identity is denied without handing
the offer to the TX guard. The independent response identity controls
descriptor/byte validity, all associated metadata/data and byte-ready.
Wrong exact identity cannot consume the held byte, even with ready.
Actual guard rejection (wrong ticket/op) is distinct from denial.
Supervisor local host_pending/ticket/abort are privileged separate
signals, not a guest or ordinary TX opcode.

The platform must provide the coherent same-clock authorization and
privileged supervisor lines; this optional composition does not add
a physical HPS register address, new clock crossing or NIC wiring.
Both guards share the actual session and independently drain; local
uploader pending/busy is additional actual transport drain evidence.
A revoked accepted RX writer still owns its transaction, and old TX
requires actual explicit local cancellation or real drain. No wired
network send claims are made.

## Tests

- Combined actual NIC at original defaults: 287,202 directed checks,
  10 full 16 KiB SRAM scans, independent FCS oracle, 13 real RX BEGIN,
  2,124 accepted source bytes, 11 COMMIT, 10 ACK. All prior RX-only
  scenarios, plus 1,634 exact TX bytes (1514+60+60). RX source maximum
  gap 3 local clocks; maximum observed RX terminal 9,877 clocks.
- 59 accepted RX bytes actually overlapped real TX SRAM copy;
  TX completion waited 327 clocks during actual RX writer, then
  independent PRX/PTX. Guest source rewrite after 1514-byte capture
  did not change immutable TX bytes. Exact simultaneous RX ACK and
  TX completion, wrong high source/reader tags and ticket, read-ready
  held with wrong reader, both owners across revocation, rejection of
  wrong admin ticket, two real drains and peer evidence before reopen.
- 16 deliberate combined binding/control/data mutants rejected.
  RX-only regression 177,376 checks, 6 SRAM scans and 16 mutants.
  Original shared NIC regression 180,621 checks, 6 scans and 6 mutants.
- Flattened generic Yosys check, no latch/SCC/undriven nets. Compare
  both underlying memory shapes against independently elaborated
  unchanged original NIC; all retained exactly plus one 379x32 clocked
  read/write word RAM. One real 16 KiB shared packet SRAM (two 8192x8
  lanes), two original 1514x8 stages in full mode. Not Cyclone fit.

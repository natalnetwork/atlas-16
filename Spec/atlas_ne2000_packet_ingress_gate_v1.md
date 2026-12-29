# M6n2d11b — opt-in source-tagged ordinary packet ingress

`atlas_ne2000_packet_ingress_gate.sv` fits in front of the existing
relative `atlas_ne2000_packet_mmio` adapter. It adds a protected identity
check to **every request and every response reader**, instead of allowing an
old service to keep using an untagged bus after a replacement. The
optional `atlas_ne2000_tagged_mmio_frontend.sv` composes it with the real
three-clock NIC frontend. Default module/board profiles remain unchanged.
No physical address, HPS mapping, independently trusted authority
provider, raw Ethernet access or PHY/STA release is created here.

## Synchronous authority and identity

The gate sees coherent h_clk-domain `boot_lifetime`, `lease_token`,
`authorized_session`, `service_authorized` and `ingress_fence` supplied
by an external trusted provider. The wrapper has a separate
`h_boot_lifetime`: it does NOT asynchronously copy the a_clk admin boot
identity. All three 64-bit tags are nonzero and must be sampled stable
before forwarding. Request tags and separate response-reader tags are
full `{lifetime, lease, session}`. Equality is a consistency check, **not
authentication**: the external provider must keep the actual tags and
fences out of unauthorized control, and supply unique boot lifetimes and
a real accepted session coherently. A raw HPS reset signal is not this
synchronous fence. Hold fence across a h_clk edge; coordinated reset and
non-reuse obligations remain independent.

- A grant is active only with stable nonzero identity, authorization and
  no fence/reset. A lease replacement inside the same boot must have a
  strictly greater lease and non-regressed accepted session. An observed
  fence or withdrawal marks the last identity revoked; merely raising
  authorization again with the same unchanged identity cannot reopen it.
  A changed boot lifetime must be genuinely new; the gate intentionally
  cannot prove global lifetime non-reuse across coordinated boots.
- Invalid identity causes combinational denial, no downstream valid,
  no ready/response/data. `req_denied` is a local observation of a
  request that cannot be accepted, not a consumed reply. A matching
  request waits for the real adapter's ready. One owner holds at most
  one accepted bus request; another cannot overtake the held response.
- A stale response reader cannot see valid, error or data, and cannot
  consume the underlying held response. Correct reader is exact owner
  with the current grant and real valid; only that ready/valid edge
  consumes. Data, offset and byte enables pass to the existing adapter
  only for a valid forwarded request. Full-word validation is still
  enforced by that adapter.
- Fence/identity change masks the gate immediately and sends a fence
  into the actual packet adapter. The next edge flushes partial bus
  staging, captured views and unconsumed bus reply; the gate clears its
  local owner. This clears neither an independently accepted NIC
  envelope nor a real NIC ticket. A lost bus success is ambiguous.
  Replacement under fresh authority may explicitly observe exact retained
  state; no fabricated ACK, replay or physical recovery is generated.

## Verification

- 218 standalone checks with the actual packet adapter and controlled
  exact peer, 37 downstream requests, 36 consumed bus replies (one
  revoked pending read), one actual packet/ACK. Wrong high bits of each
  request and response tag, held owner, zero/old lease, service/fence
  withdrawal, repeated lease/session, greater lease with regressed
  session, partial word response, lifetime-only replacement flushing
  stage, and exact retained-owner reconciliation tested.
- Ten deliberately broken gate variants rejected. Generic Yosys 0.52
  standalone: 579 registered bits, no RAM/latches/logic loops/undriven
  nets. Flattened actual tagged NIC: 9637 registered bits/3601 cells vs
  untagged 9186/3514; all RAM shapes exactly identical (four packet SRAMs
  plus three small register-array memories preserved by this Yosys
  version). No new packet memories, no latch or SCC. This is generic
  synthesis, not FPGA physical timing or fitted resources.
- Actual tagged three-clock NIC C/RTL default test passes complete RX/TX
  frame/loopback plus explicit wrong requester and wrong response-reader
  probes both before and after authority replacement. Full extended
  maximum-frame run is separately recorded in TEST_REPORT.md.

Reproduce from repository root with Icarus and optionally Yosys:

```sh
python3 Tools/test_ne2000_packet_ingress_gate.py --mutations --yosys yosys
python3 Tools/test_ne2000_tagged_mmio_structure.py --yosys yosys
python3 Tools/test_atlas_ne2000_host_full_cosim.py --tagged
python3 Tools/test_atlas_ne2000_host_full_cosim.py --tagged --stress
```

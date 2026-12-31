# DOS2al — Separate relative HPS file windows, source candidate

This profile derives from the existing checked-in Stage A evidence and
the separately proposed protected DDR/ATB1 Qsys source. It does not
modify any existing Quartus board project, generate Platform Designer
output, or authorize any MMIO. The native DOS2af opt-in top already has
distinct AFSB and AFGE slave interfaces. The new candidate makes the
corresponding interfaces available as two independent same-clock
conduits. Their actual board mapping and independent trust inputs
remain a separate gate.

| Window | Proposed relative LW offset (bytes) | Span | Address |
|---|---:|---:|---|
| Existing proposed ATB1 | 0x40000 | 256 B | 6 word-address bits |
| AFSB | 0x40400 | 1024 B | 8 word-address bits |
| AFGE | 0x40800 | 128 B | 5 word-address bits |

The stage-A generated metadata is examined in both HPS LW interfaces
and both ARM maps; candidate windows must not collide with any decoded
range and must remain inside the LW aperture. ATB1 itself remains a
previous *source candidate*, not a newly generated or physically proven
endpoint. New source preserves preceding modules, connections and
exports; no direct raw DDR master. No absolute host physical address
provided and physical access remains prohibited until generated metadata,
complete QIP, board and clock/reset reviews, trusted supervisor and
actual hardware qualification.

`atlas_file_hps_windows.sv` transparently forwards word address, read,
write, byteenable, writedata, readdata and waitrequest for each separate
bus. Reset clears both directions and prevents strobes. The wrapper is
only for the same host clock, and supplies no independent admission
bits, ROM trust, owner, lease or boot value. The existing native file
transport handles clock-domain crossing and access protocol; the
physical trusted supervisor must qualify the exact read-back ROM, the
independently authenticated owner and recovery status outside these
Avalon write endpoints. A reset is not proof of completed transactions;
the actual controller must handle withdrawal and drain.

## Reproduce

```sh
python3 Tools/test_prepare_file_qsys.py
python3 Tools/test_review_file_qsys.py
python3 Tools/test_file_hps_windows.py --iverilog-root /path/to/iverilog/usr
```

Source derivation verifies both map ranges and retains prior topology.
RTL: 4,096 randomized simultaneous forwarding/reset checks, four
compiling crosswire/reset/byteenable defects rejected. Reviewer:
15 independent defects rejected in **synthetic** generated metadata
and top-HDL fixtures, including master aliases, overlap, address unit/
width/latency, byteenable, waitrequest, wrong clock/reset wiring and
cross-route. Existing overlay source and generated-fixture regression
also checked. This is not a real vendor generation or synthesis result.

`python3 Tools/prepare_file_qsys.py <new-empty-directory>` creates the
source-only project for later controlled generation; it refuses an
existing directory. The proposed relative locations may only be
considered after independent review of actually generated metadata and
top HDL using the narrow `Tools/review_file_qsys.py` checker plus full
base QIP, fabric, exact source and board review. This checker returns
`physical_access_allowed: false` even on success. No programming file
or board integration is produced.

Next: connect the actually reviewed generated conduits and ATB1 loader
to a separate board candidate without changing the existing board;
implement independent held-ROM digest and durable owner/lease admission,
real drain, full board fit/timing and physical acceptance. USB mount/
controlled unmount and native guest routing remain open.

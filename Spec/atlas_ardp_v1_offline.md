# Atlas Remote Development Protocol v1 — offline reference

This is the first implementation checkpoint, **not a network listener,
real simulator adapter, SSH endpoint, or FPGA remote access**. The included
provider is only a bounded memory fixture; receipts name it
`simulator-fixture`, generation 1. No native guest cycle changes, no
hardware or real filesystem calls. The local integration chooses the
provider and monotonic time; remote input cannot create or enable a
session.

A request is one UTF-8 JSON object followed by LF, total at most 65,536
bytes. Duplicate keys, nonfinite values, wrong shape and malformed UTF-8
are rejected. Example:

```json
{"v":1,"seq":1,"cmd":"capabilities","args":{}}
```

A successful receipt has fields `v`, `seq`, `provider`, `generation`,
`ok`, `error`, `result`. Unknown or malformed sequence values are not
reflected. Accepted operations consume the next consecutive uint32 ID
starting at one; rejected frames do not dispatch a provider call. A
known provider error consumes the sequence, and reports a definite
error. An ambiguous lost reply fences the session: do not retry. The
reference expires after 30 idle seconds or 120 total seconds. Session
enable/close are local operations; after close or fence use a new
explicitly enabled session. Input held by the fixture is neutralized on
close/expiry/lost reply; an actual provider must implement authority
loss handling independently.

| Command | Arguments | Meaning |
|---|---|---|
| capabilities | {} | Enumerate supported typed operations |
| status | {} | Fixture status, not real OS status |
| file.write | path, offset, data | Hex chunk, up to 4096 bytes; no sparse writes |
| file.read | path, offset, length | Bounded hex chunk |
| input.key | code, down | 0–255 key code; Boolean press/release |
| input.pointer | x, y, buttons | 1280×720 bounds, 3-bit button mask |

Only relative constrained ASCII test paths, max 128 characters, 32
per component; excludes dot/dot-dot, empty components, absolute paths,
backslashes and drive syntax. The fixture allows at most 64 files,
256 KiB per file, 1 MiB total. No shell, raw MMIO, boot, firmware,
media, compile/run, screenshot or trace commands are advertised. These
must stay unsupported until a genuine provider has been demonstrated.

Run `python Tools/test_atlas_ardp_reference.py`. 16 independent test
methods passed, covering default-off, malformed frames, scope and
chunk limits, sequence and expiry, uncertain writes, lost input,
neutralization, bounded fixture volume and definitive errors. This is
an offline functional reference, not transport/authentication or
physical qualification.

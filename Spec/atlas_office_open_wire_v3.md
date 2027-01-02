# Private inverse Office transport (ADC1/ADR1 v3)

This transport provides a typed, bounded read from an independently guarded
AtlasFS generation to an exclusive native receive stage; it does not open a
generic guest file API. Versions 1/2 remain distinct. This implementation
is host-side and its native receiver/authority observation is not yet linked.

## Trusted workflow

- A supervisor binds an independently authenticated boot/lease/owner and
  exact prior receipt. A trusted job fixes the selected profile, exact
  accepted executable, ROM fingerprint, target filename, version, session
  and freeze epoch. Only a canonical `.ASH` or `.ADB` name can be selected.
- Guarded store returns exact current SHA-checked generation bytes.
  Decode the exact accepted application image and canonical typed file;
  profiles SHEET01, DB01, DB02 yield respectively 260, 286, 298 state bytes,
  with first 140 bytes zero. State is immutable, never a guest-selected
  memory address. Every packet checks the guarded source before and after
  exchange; the previous bank stays active while receiving.
- For each of five ordered chunks (maximum 60 bytes), independently observe
  the exclusive receive stage before and after exchange. Full state CRC32
  must be validated in native consumer before commit. The CRC is an
  integrity check, not cryptographic authority.
- Commit reply contains no state bytes. No success until actual mailbox
  consumption and ACK are independently observed and native witness shows
  the opposite bank active, stage scrubbed and exclusivity released. Result
  contains no guest pointer or mutation outcome. Consumed job cannot replay;
  a fresh bind, lease and monotonically increasing job ID are required.
- Any malformed frame, conflicting witness or lost guard fences and revokes.
  Ordinary AFW requests are denied on this private route. No durable SAVE
  callback, destination write, partial payload on error or change to volume
  generation. No physical HPS or FPGA authority is created by this model.

## Little-endian frames (existing 282/62 word mailbox)

Request 564 bytes: ADC1 (0), version 3 (4), op 1 chunk / 2 commit (5),
mode + 4*old_bank (6, u16), boot (8, u64), transport epoch (16, u32),
owner (20, u16), total bytes (22, u16), version (24, u32), offset (28,
u32), session (32, u16), freeze epoch (34, u16), profile (36), zero
(37–39), candidate CRC32 (40, u32; zero for chunk), zero (44–559),
frame CRC32 (560, u32).

Reply 124 bytes: ADR1 (0), version 3 (4), op (5), status OK (6, u16),
boot (8, u64), epoch (16, u32), owner (20, u16), phase (22; sending 1,
complete 2, commit reply 3), flags (23), version (24, u32), next offset
(28, u32), total (32, u32), receipt generation (36, u64), sectors (44,
u32), session (48, u16), freeze epoch (50, u16), profile (52), bytes
count (53), zero (54–55), candidate CRC32 (56, u32), payload (60–119,
zero padded), frame CRC32 (120, u32).

Host tests use the prior actual CPU projection fixtures and actual
synchronous AFSB RTL; native receiver witnesses are explicitly modeled.

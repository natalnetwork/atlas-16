# ASV0: fixed OPEN/SAVE scheduler branch fit (source-only probe)

This is a **fit and branch proof**, not a new scheduler controller,
new native authority, physical address assignment, released ROM,
storage grant, file operation or board artifact. The older exact
AON1 image remains unchanged. Its existing cold SAVE gate was
already linked in page 4 but not exposed by the ordinary OPEN-only
scheduler. AON1 common is 24,575/24,576 and page 0 8,191/8,192;
adding code there without accounting is not viable.

## Exact compact fixed targets

The probe replaces the old OPEN-only branch with a fixed-token
dispatch: from the existing private fixture word at 26345, zero
continues to the ordinary keyboard read, exactly 1 branches to the
fixed existing OPEN entry, and exactly 65535 (-1) branches to the
fixed existing SAVE entry. Every other 16-bit token continues to
ordinary keyboard. No externally supplied branch address and no
sign-only permissive test. The Hack ALU's D-1;JEQ and D+1;JEQ
conditional branches avoid extra arithmetic instructions or D writes.
The zero fast path remains the same four scheduler instructions,
rather than burdening every keyboard poll with the SAVE checks.

Two existing common SAVE gate range checks (selector and saved page,
0..7) use the exact bitwise high-bit test already verified for OPEN,
saving four words and paying for the four additional scheduler words.
All eight page sizes and 67 far gates remain identical; one common
and one page-0 word remain free. Page4 has 670 free words, page5 has
1,750; 6,855 words are free across overlays. This is source link
capacity, **not** Quartus utilization or physical timing.

Exact probe-only SHA256:
54e51590e7a22415c9ed33247a0c3ee65501f0b7d75b513b126d832b6f4693ce.
The prior 28276e… AON1 fixture remains pinned; no C client is
repinned to this probe. New dedicated SAVE/OPEN scheduler controller,
exact actor read/retirement proof, separate bound operation type,
confirmation UI and physical qualification remain mandatory.

## Evidence

`Tools/test_atlas_native_office_save_scheduler_fit.py` passes
196,608 exhaustive 16-bit comparisons (range and both exact token
tests), six actual synchronous CPU/overlay runs with exact 90,112
word write/readback each. The test alone supplies an isolated token
and starts at ordinary KEY_POLL. It stops at the actual fixed branch
target, before the cold gate executes; no grant, file I/O or dynamic
jump is exercised. No native RAM write before the branch.

| Token | Destination | Checks | Retirements |
| --- | --- | ---: | ---: |
| 0 | keyboard | 90,126 | 6 |
| 1 | fixed OPEN | 90,125 | 6 |
| 2 | keyboard | 90,130 | 10 |
| 65535 | fixed SAVE | 90,127 | 8 |
| 65534 | keyboard | 90,130 | 10 |
| 32768 | keyboard | 90,130 | 10 |

Total 540,768 checks / 50 retirements over the six runs.
Compared with the existing AON1 branch-only bench the normal zero
poll remains six retirements including keyboard read. The precise
OPEN branch costs one additional retirement; SAVE takes eight.
An unexpected nonzero token takes ten but reaches only the keyboard.
These are instruction retirements, not measured FPGA latency.

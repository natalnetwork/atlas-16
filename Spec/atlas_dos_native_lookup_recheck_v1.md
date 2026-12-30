# DOS1f4b1 — one-use native recheck after legacy LOOKUP

This isolated IR2 candidate extends ROMBANK9h. It is not a production
SDK, native reader grant, FAT32 path or physical board release. Existing
IR1 (default) and ROMBANK9h (explicit IR2 without recheck) remain pinned.

## Why recheck rather than preserve a prior check?

Legacy LOOKUP is also the actual application loader's directory reader.
It clears private state/count before scanning. Keeping the old receipt
would silently cross a revocation boundary. Instead a trusted functional
host may arm the next lookup with the exact current checked MOUNT
receipt, and the same shell completion counter. A copied receipt is
not an authorization, a later command invalidates the arm, and rearming
cannot replay the prior lookup. At actual LOOKUP_BEGIN, the host
captures only private immutable expected words and generation, revokes
the old check and clears live lease words, then asks the existing
verified provider to begin its real metadata scan. Native code clears
state and count; saved generation/header and protected record bank are
retained. Host suspension is not a visible lease or grant.

```mermaid
flowchart TD
 A["Checked MOUNT: marker4/state4"] --> B["LOOKUP: old receipt revoked; state0/count0"]
 B --> C["Verified exact result; host marker5"]
 C --> D["Bank4: protected read + CRC"]
 D --> E["Distinct checked receipt: marker4/state4"]
 E --> F["Legacy file load: withdraw receipt"]
```

Only the two real parser completion tails redirect to a common cold
boundary. For the success branch the host witnesses each actual result
word store (RAM110–114 at its exact PC), then status9 at its exact PC;
provider independently checks all metadata, exact name and result,
immutable generation, and live cache. Status10 never arms the recheck.
A forged result at the right PC without the actual store sequence is
not sufficient. The host compares the saved header/lease, state=0,
count=0, no native mount, and complete protected occupied records.
Only the designated four live lease words and marker5 are written by
the host, marker last. The guest derives COUNT itself from validated
RAM245/47, bounds it to 256, and rereads all occupied records under
protection. The native preconditions require profile2, shell5, mounted
legacy state, status9, lookup operation1, idle HAL, no owner, native
state0 and no native mount/count; they recheck prior to commit. Shared
same-page CRC validates each 16-word record. Event10 takes existing
checked far gate from bank3 to bank4 and returns through bank3 to the
original common selector-return checks. Marker4 then state4 are the
last native proof stores; the host checks actual effective addresses,
words and exact retirement sites before issuing a distinct lookup
receipt. A CRC-valid retained mutation after native reads still fails
independent host comparison. The receipt ceases to be current when
legacy file loading leaves shell5/idle/lookup status, on reset, remount,
new lookup or evidence failure. Actual ATX3 owner issuance occurs
later and does **not** make this receipt a valid native read grant.

Public SYS remains unavailable. Neither ready2 nor valid marker1 is
written by this candidate. The existing actual private query still
rejects checked4 even with a valid fixture owner. The host is trusted;
this is not isolation from hostile code running in the host or a
physical memory protection mechanism.

## Measurements

Explicit IR2 ROM SHA256
`cd65a4241d569de5370ab63202688c6f5eb03574a6369a35e5308b429c190d66`,
HTML `09b80d188d68aae952e12c52d565985037e020d8d68e463a7c6b313d25557c77`.
Common 24,402 words (174 free, +51), bank3 7,536 (+6), bank4 1,086
(+489), 51 gates. Prior IR1/IR2 hashes verified unchanged. Ordinary
lookup takes six extra cold guest instructions; there is no new
per-keystroke dispatch. Three successful paired actual images cover
345 records and 5,520 extra protected reads, with identical visible
text, sectors and staged words. Cold cost is linear in record count:

| Actual command | Records | Extra functional retires |
|---|---:|---:|
| TYPE B.TXT | 5 | 68,688 |
| RUNGUI COUNTER.ATX (real owner, then close) | 84 | 1,145,851 |
| TYPE F000.BIN | 256 | 3,500,610 |

Unarmed and stage-only boot/MOUNT exact; both ordinary TYPE cases +6.
Actual GUI font+launch+close pair differs by -1 due to interaction
polling alignment, with exact visible result and storage counters.
Real Writer workload 42,810,966 → 42,811,047 (+81, 0.00019%);
BASIC 25,934,745 → 25,934,747 (+2, 0.000008%). These are functional
guest retirements, not FPGA timing or bandwidth. Cold recheck must not
become a routine hot file read; later publication must preserve safe
proof lifetime and reuse when authorized, not recheck for each byte.

Synchronous actual CPU/IR2 store/bank adapter fixture: 10 post-lookup
cases (positive+9 faults), 64 additional protected recheck reads,
4,058,012 retires, 8,168,301 checks, 2,736 writes/3,817 reads overall,
29 actual IRQs (17 bank4), 67 cold selector requests, no native mount.
All actual selected instructions checked; ordinary prior IR2 RTL ledger
exact. Fixture supplies trusted shell context/marker at genuine native
parser return; offline functional and Chromium runs independently
exercise actual shell/provider/host provenance and lifecycle. Real
browser successful TYPE, missing file and reset tested without traffic
or page errors. Two compiling semantic mutants (native CRC skip,
retained host comparison skip) rejected. Faults include no arm, failed
lookup, stale generation, wrong result, forged result/status return,
changed bank during/after check, copied/replayed receipt, unrelated
command, reset and forged RAM request.

[Reproducible ledger](atlas_dos_native_lookup_recheck_cycles_v1.json).

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk
python Tools/package_atlas_dos_native_check8_candidate.py SDK32.zip FreeSans.ttf /tmp/wide
python Tools/package_atlas_dos_lookup_recheck_candidate.py SDK32.zip FreeSans.ttf /tmp/recheck
python Tools/test_atlas_mount_metadata.py /tmp/wide/APPS32.IMG /tmp/wide/ALT.IMG /tmp/vectors
python Tools/test_atlas_native_stage_vectors.py /tmp/vectors
node Software/simulator/test_dos1f4_lookup_recheck.cjs /tmp/wide/candidate.html /tmp/recheck/candidate.html /tmp/vectors
python Tools/test_atlas_dos_native_check_rtl.py FreeSans.ttf --iverilog-root /path/to/iverilog/usr --profile 8 --lookup-recheck
python Tools/test_atlas_dos_native_check_rtl.py FreeSans.ttf --iverilog-root /path/to/iverilog/usr --profile 8
python Tools/test_atlas_dos_lookup_recheck_mutations.py /tmp/wide/candidate.html /tmp/recheck/candidate.html /tmp/vectors
python Tools/test_atlas_dos_lookup_recheck_regressions.py /tmp/wide/candidate.html /tmp/recheck/candidate.html /tmp/wide/APPS32.IMG
python Software/simulator/test_dos1f4_lookup_recheck_browser.py /tmp/recheck/candidate.html /tmp/vectors --chromium /path/to/chromium
```

Next step: a distinct one-use, immutable pending proof retained only
through verified actual app load, exact file/payload checks, and owner
issuance. Explicitly validate owner ACTIVE/HIGH, launch arm, live state14
and mode; then add separate marker6→ready2 transition and exercise actual
private owner QUERY and FILE before any public ABI. Do not equate the
current check receipt with a permission. Hardware and durable writes
remain open.

# Office trusted file-choice proposal, source-only

The OfficeIntent1/AOI1 event tells the HPS that a user requests OPEN
or SAVE. It is deliberately not a grant. This broker supplies a
bounded read-only file list and one-shot selection proposal, to be
connected to a native dialog in a later step.

The guarded AtlasFS catalog checks the full current generation's
verified SHA-256 and a live pinned directory witness before exposing
only canonical names from that exact receipt. No file payload is
returned and no file is created, written, removed or replaced.
The existing store's durable interface is unchanged. The catalog is
limited to 256 names; sheet exposes .ASH, database profiles .ADB.
Paths, lowercase and incompatible extensions are rejected.

A broker is bound to a boot and coordinated reset generation. BEGIN
discovers a fresh native AOI1 notice, spends its serial, loads the
guarded immutable catalog, and re-observes the identical notice.
The trusted human-choice interface must present the list and receive
a file name; it is not itself guest-callable. CHOOSE re-observes the
exact notice, rechecks the current generation and catalog, and
observes the notice again. OPEN requires an existing file and no
replace flag; SAVE may create a new name, or replace an existing
name only with the explicit affirmative replace choice. Incompatible
names or a missing overwrite confirmation are correctable UI errors.
Cancel, stale generation, mount removal, lost notice, completed
choice or uncertain observation invalidate the proposal as appropriate;
a spent serial cannot start a second choice. No native job or file
operation results from this proposal.

Tests: 43 guarded regular-image checks, including all 256 entries,
empty catalog, wrong extension/path/case, missing file, duplicate
choice, explicit overwrite, stale event, wrong generation, lost
mount, blocked read and unguarded directory. Existing store regression
12 tests plus independent parser corpus (6 valid, 102 rejected).
Three actual complete-ROM GUI keyboard -> retired scope -> asynchronous
AOI1 -> C client -> guarded immutable AtlasFS catalog -> trusted
selection proposal tests: 107,057 checks each and identical before/
after disk images. The interactive human-choice action and independent
app admission are test fixtures; native dialogue rendering and actual
command dispatch are not yet implemented. Hardware was not accessed.

Next: native file-dialog UI and independently qualified selections,
exact fresh proposal-to-grant binding and cold-gate entry. Existing
OPEN/SAVE code identities must remain separate until a combined ROM
profile has been revalidated. No new physical MMIO contract or
release qualification follows from this test.

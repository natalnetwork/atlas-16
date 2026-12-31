# DOS2x/y: banked native handoff and bounded application SAVE

Two separately opt-in ROM candidates preserve the default profile. DOS2x moves
the cold write grant / BEGIN reply to overlay page 7 with selector and inverse
scope checks, saved IRQ scope, and selection readback before ARM. DOS2y adds a
private SYS44 SAVE request to a real native ATX3 application event (EV19,
stage TYPE5): 56-byte typed envelope plus 0–456 payload bytes. This is not a
general public file API or a large-file writer. SYS43 remains BEGIN-only.

The guest cannot supply a transaction ID: the native service obtains it from
the validated BEGIN reply. The protected stage stays immutable; repeat grant
echo validation on each operation, then BEGIN, optional CHUNK, COMMIT, RELEASE.
A verified COMMITTED or UNCHANGED outcome retains its receipt before release.
Lost or invalid confirmation fences the transaction (BSTATE3); do not retry
automatically, do not pretend it was aborted, and do not silently exit or
switch mode. Resolve independently with the trusted service. The successful
path returns control only after a validated RELEASE.

RAM 3682–3706 retains operation/result, generation, sector count, digest, next
offset; 3720–3731 retains diagnostics. These are private kernel data, cleared
on boot/revocation. See the executable tests and JSON reports for exact
wire bytes, cycle counts and fit budgets.

The test service writes only synthetic POSIX regular-image files, with exact
image comparisons against the reference update and old generation retention.
No physical flash, USB, FAT32, power loss, actual ARM daemon or CDC acceptance.

## Reproduction and measured result

Run `Tools/test_atlas_atx3_file_begin_transport.py --banked` for DOS2x
(14 cases), and `Tools/test_atlas_atx3_file_save.py` for DOS2y (six cases),
with the explicit FreeSans font and Icarus root arguments. Test both
profile candidates separately. DOS2y result ROM SHA-256:
`df29473fdc95da9e69c75ef833a98f202d7a6e6b572ef14625c265ef34e30b25`.
Common 23,781 words, 795 free. Exactly 22 wire round trips across six
native SAVE scenarios: odd length (3 bytes), maximum (456), empty, digest
mismatch (unchanged), replacement, and corrupt COMMIT response after
successful storage (fenced, read-only host reconciliation).
Exact image comparison, prior image retention and verified receipt;
normal odd-length full path 215,269 retired CPU instructions, maximum
225,661. These are CPU model retirements, not physical storage latency.
Negative baseline: previous DOS2x loader rejects the new SYS44.

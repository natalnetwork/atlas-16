# DOS2ba — committed native Writer event to document snapshot

This **test-only linked candidate** closes a source-data gap in DOS2az:
its previous Writer examples supplied a prepared work-state fixture. Here
the actual banked ATX3 loader, event engine, Hack CPU, CPU bank bridge,
protected bank selector and delayed backing memory execute an unseeded
Writer 0.1 image and its edits. No document words are initialized by the
snapshot fixture. A successful event writes the inactive state and frame,
restores and checks the original bank selector, publishes the new bank
and mode, then reports event success. The snapshot is invoked at that
exact YIELD continuation before the event returns, not from stale work
RAM following a failed event.

The fixture alone supplies an explicit request word (3735=1), phase,
owner/high-water/authorization and monotonically increasing version.
The generated link branches to the unchanged DOS2az serializer only at
successful YIELD after the selector and mode stores; request 0 or invalid
2 takes the ordinary continuation. `DONE` returns to the fixed native
`A3B_RETURN_RAW`, not a guest-selected address. No original application
or ROM image is changed, and the fixture is not a trusted production
provider. No extra production event instructions are introduced. A
future actual service should be invoked on a cold explicit save boundary,
not add this fixture request test to every keystroke.

`Tools/test_atlas_native_document_commit.py` uses an independent Writer
VM oracle for the reference document, complete committed state and frame.
`Hardware/tb_atx3_banked.sv` adds a disabled-by-default test parameter;
it checks bank protection and delayed failure, restricts local accesses,
compares owner/version/mode/bank/length and all 512 packed words for each
capture, and verifies that unrequested/invalid or failed events leave the
capture storage untouched. The test removes the hook with `--negative`:
expected failure is missing/incorrect snapshot metadata at the first event.

## Next gate: actual trusted lifetime and storage reservation

The fixture words 3732..3752 overlap the earlier AES1b modal phase:
3616..3736 is modal request/control/receipt and 3737..3772 modal header.
They cannot be reserved globally and held while opening a modal dialog.
The snapshot output 5500..6011 is outside the static scene 4096..5435,
but inside the existing general loader/BASIC staging 4096..6143. A
persistent snapshot cannot survive a new LOAD, MOUNT or BASIC phase in
that range without a separately proved exclusive lease. Therefore the
next integrated profile must either admit the entire copy/transfer and
scrub inside a serialized cold save lifetime (no modal, load, BASIC,
mode change or revocation before consumption), or explicitly allocate
nonoverlapping protected storage. Returning to the normal scheduler
with a live marker in these ranges is not acceptable. The exact
application identity must also be tied to a validated immutable loaded
image, not the Writer name or displayed frame. The actual existing
DOS1f4b2a host application proof validates the exact copied split image,
but is not currently a production writer-specific authority.

Still required: native trusted explicit request/version issuance without
reuse/wrap, exact admitted image identity, exclusive allocation and
revocation, HPS capture and FWR receipt binding, FAT32/physical media.
No filesystem operation or new public SYS is implemented in this slice.
The currently running TimingFix R4 Quartus kit remains exactly pinned.

## Measured result (simulation)

22 real native Writer events including TEXT/GUI switching, insert,
backspace, cursor action, invalid profile and third inactive-state write
failure. Ten successful captures; 5,120 exact packed words; 52,506
serializer retires total. CPU/bank simulation 5,159,671 clocks and
2,149,161 retires, 42,641 external reads and 45,527 external writes.
Failed/unrequested/invalid request events did not modify the 512-word
snapshot area. The disabled-hook negative run fails the first metadata
assertion as expected. Existing banked instruction reference: 1,684
loader cases (706,918 instructions), 654 events (30,887,391 instructions)
passed. These are isolated simulation results, not native production
save latency or physical DDR measurements.

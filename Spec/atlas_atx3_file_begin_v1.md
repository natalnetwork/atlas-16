# DOS2u: private application-originated typed BEGIN preparation

This experiment is explicitly selected only on exact DOS2t. It is not
a public SYS ABI, an HPS grant, a write operation, or an SDK/physical
release. The old optional SYS42 remains a generic private capture.
A typed request is created only by the experimental SYS43 and must
survive the actual VM event and accepted text render before materializing
native fields.

## Exact app envelope

Two VM operands (logical heap word index followed by byte count) select
exactly 56 bytes. The protected stage performs the same bounded copy as
DOS2s; the experimental SYS43 uses exclusive bank6 role EVENT16,
distinct from loader13/generic capture14 and bank7 scene15. App type is
stamped from that checked role, not the app's bytes. Application
supplied data are little-endian:

| Byte offset | Length | Field |
|---:|---:|---|
| 0 | 2 | operation, exactly 1 (BEGIN) |
| 2 | 2 | flags, 0 or 1 (replace allowed by request only) |
| 4 | 4 | total expected byte length, unsigned 0..4,194,304 |
| 8 | 16 | canonical name, uppercase ASCII letters/digits first; afterward also dot, underscore or hyphen; zero suffix only |
| 24 | 32 | expected SHA-256 digest of intended content (untrusted until service verifies it) |

The name is a flat AtlasFS name, not a host pathname. No app-provided
boot/lease/epoch, transaction ID, physical pointer, offset or raw wire
frame. The type is validated locally but never grants filesystem access.

## Lifecycle

Owner/mode/active state bank are captured with the private stage, then
bound to the actual committed VM event. RAM3653 is experimental type
(0 generic, 2 typed); RAM3654 private local job outcome (0 none,
1 prepared, 2 malformed). RAM3655..3658 temporary name-validation
scratch. Marker 1 speculative, 2 committed event copy, 4 materializing
native fields (not usable), 3 complete but **unarmed** local BEGIN.
Every guard is explicit: native owner/high-water, native grant marker,
request mode, active state bank, actual successful event and render
phase, no pending HAL/file/ARM/other bank role, no boot/epoch fields,
timer-only IRQ, and empty native descriptor prior to materialization.

After validation of the entire envelope, mark materializing and copy
native op, flags, expected length, canonical name to RAM3624..3638,
transaction=0, byte count=32, and exact digest to RAM4736..4751,
remaining payload words zero. Recheck ownership, mode, bank, phase
and IRQ at publication; result first, marker3 last. ARM3616 remains
zero; boot/epoch remain zero. A repeated render observes the prepared
marker and does not change or dispatch it. Malformed input scrubs
the event staging and returns to kernel idle with a private failure,
not an application-visible error event yet. A renderer busy outcome
cannot prepare. A normal owner revoke clears prepared/materializing
descriptor and payload before the previous stage scrub; stale launch
traps before deleting potentially fresh loader input. A partial
materialization fault traps with marker4 and no permission. A
controlled revoke-hook test cleans that partial state; real hardware
reset/drain/recovery is not demonstrated.

The old typed fixture dispatcher remains separate. It cannot consume
an app-originated job through its existing render-boundary route,
even if an ARM bit appears. The next step is a truly independently
authorized host boot/lease association, retained transaction and
receipt checks, actual HPS submission and observable application
success/failure. Further CHUNK/STATUS/COMMIT/ABORT/RELEASE and
a public SDK API still need implementation and qualification.

## Qualification method

- Actual native app image loads and executes START/KEY; it builds
  its own envelope with VM stack/heap stores, then changes the
  source name/digest after the copy. The native kernel runs the real
  scheduled text renderer against a bounded accepting-ready/count
  test peripheral; every empty-frame word and commit counted.
  An independently supplied initial owner-grant fixture remains
  necessary. No success continuation is injected for the typed job.
- An isolated instruction-model sweep seeds an already committed
  stage for 1,056 filename vectors, checking every byte value at four
  positions and all zero-padding boundaries against independent
  canonical ASCII rules; 170 accepted, 886 rejected.
- Compare preceding loader/START, generic SYS42 and actual C-peer
  dispatcher paths, acknowledging the one intentionally expanded
  structurally valid opcode. Preserve exact outputs and disclose
  any changed retirement counts. No physical performance claim.

## Results (final candidate)

ROM SHA-256 ce83caa94aa68c490edcccab1db4350142a1ef27d6a3e66fbc62409c4e8005e5.
Common 23,104/24,576 words, 1,472 free; 930 words used by this step.
24 real synchronous CPU/IR2/DDR cases: four complete local jobs, ten
malformed envelopes, seven scope/commit faults, one busy renderer and
two failed events. 11,641,009 checks, 4,830,193 retires, 24 precise
IRQs; 3,604 exact empty-frame cells per accepted render. The typed
job's materialization starts after the accepted real renderer path
and the stage remains exact despite later heap stores. Owner-loss
injected before publication leaves marker4 and no ARM; controlled
owner revoke erases the partial descriptor. Nine independently
compiling omissions rejected. Filename sweep: 1,056, 170/886,
3,114,650 instruction-model retires. Actual functional test also
checks stale launch, repeated render and failure scrub.

The 16 existing generic stage cases have the same committed/denied
results and IRQ count (459,064 retirements, +356 over DOS2t). The
1,690 loader corpus now accepts one additional structurally valid
SYS43 row (241 accepted instead of 240); seven actual START events
and their 553,694 retirements exactly unchanged. Total loader
retirements +3,956 including the one newly accepted opcode. All 43
desktop scene cases and counters exactly unchanged. Six real native
C-peer dispatcher cases have identical wire/image hashes, response
and idle/IRQ counters; the new type-test adds just four native
retirements and eight simulated clocks per operation. This is a
measured opt-in tradeoff, not a physical timing claim. See
atlas_atx3_file_begin_tests_v1.json, including separate test models.

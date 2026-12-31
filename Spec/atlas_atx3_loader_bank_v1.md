# DOS2r — banked cold ATX3 loader

## Release boundary

Explicit opt-in eight-page ROM, pinned to the exact DOS2q predecessor
`66f660dd28abd4c1b40023b9a4659b42305f9195796e1bf08be69118482f7864`.
This frees common ROM for the designed typed application file envelope. It is
not an application file API, a new published SYS, a target Quartus build or an
alteration of the released SDK. The standard linker options keep their old
images. The native loader's 295-word validation/copy algorithm is preserved,
except its old indirect return is replaced by a fixed guarded shell return.

## Link and scope

The real `SHELL_APP_BEGIN` path first revokes the previous owner, then
establishes the one legitimate loader continuation, `SHELL_APP_LOADED`.
The private common loader gate checks that exact continuation, an inactive
BASIC phase, no previous active owner or app authorization, no outstanding
file handle/bank/ARM, and idle shared gate fields. It validates the current
selector (0..7). IRQ context must be clear; if enabled the controller must
have the existing timer-only mask and exact common TIMER_ISR vector. The
same scope and IRQ conditions are checked at the bank entry and return.

`GATE_BUSY=7`, `EVENT=13` are exclusive to this explicit candidate.
SAVE_PAGE (3524) stores the caller's selector; SAVE_D (3523) stores its
ones-complement while the gate is active. The page6 entry and return verify
both and the current selector before continuing. The normal generated far
gate selects page6 and reads back the selector. The loader reads its
previously checked extent and copies an entirely valid ATX3 image to the
existing split immutable code ranges; no new native RAM addresses are
exposed and no application-controlled PC is executed by this loader.

Return restores the caller's selector with a readback, clears the private
gate, then jumps only to SHELL_APP_LOADED. Faults trap, never issue a
new owner or resume the shell. Early guards deny before any copy; a
fault injected *after* code copy can leave inaccessible copied bytes,
but it cannot publish the shell continuation/new application owner.
The paired native START event begins only after the actual fixed return.

## Verification

Final candidate ROM SHA-256:
`c81b4299e2e1430a60a320c42020f3df5205b64aa1c5927d59ff00a3817ad8b8`.
Common 24,530 → 24,445 of 24,576 words: 85 words recovered, 131 free.
Page6 385 words (was 4). The earlier functional spike that recovered 150
words did not include these additional redundant selector and IRQ guards
and is not the accepted design.

The actual synchronous Hack CPU plus verified 90,112-word instruction
overlay ran 1,683 existing loader corpus cases and 7 real shell START
cases for Editor, Writer, counter, and a maximum-length split app in
TEXT/GUI. At the verified file-read boundary the fixture supplies the
bytes and prior state; execution actually enters SHELL_APP_BEGIN, revokes
the previous owner, invokes the relocated loader and returns to the fixed
shell path. Every accepted code word, untouched remainder, source extent,
selector and native owner lifecycle are checked. The selected START cases
execute the real VM plus bounded delayed synthetic DDR banks, and compare
every committed state/frame word against the independent existing app
reference. Ordinary input file/size/status is fixture evidence; this is
not a physical full boot-to-file test.

Both ROMs: 1,690 cases, 240 accepted, 1,450 rejected, 7 START events,
568 precise injected timer IRQs accepted/returned. The current linked
loader permits SYS32..41 (the historical isolated decoder's whitelist
ended at 39; three SYS40 corpus cases are valid in this linked profile).
Previous grant teardown and high-water behavior, all eight initial
selectors, failed selection/readback, and immutable input/copy are tested.
The fixture injects the known IRQ source, not a physical timer measurement.

Candidate loader boundary retires 1,997,218 vs 1,500,358 predecessor:
+496,860 = exactly 294 extra per cold invocation. At a hypothetical
two-clocks-per-retirement 50 MHz CPU this is 11.76 µs of simple
instruction work, excluding actual DDR wait/timing. All seven actual
START event retirement counts and final instruction selectors match
exactly (553,582 retirements total). No hot event/KEY_POLL path change;
the extra cost is paid only when loading an application.

14 injected fault cases fail safely; nine compiling guarded-loader
omissions rejected with specific behavioral witness. This includes
wrong gate/scope/IRQ, corrupt redundant saved selector, wrong caller,
failed selector/restore, and unclosed exclusive scratch. Loading
preserves the prior app's verified copy on invalid input. The original
default four/eight-page profile pins pass unchanged. The separate prior
file-dispatch regression uses the relocated-ROM profile to check that
the existing protected file gate remains independent.

## Limits and next step

No public source-level API is allocated. The actual existing browser
app-proof observer requires idle gate fields during its old loader
profile; it is deliberately not relaxed globally. A future trusted
production adapter must verify the exact additional bounded loader
phase and both selector transitions before accepting a new full app
receipt. The current opt-in candidate is not the shipped browser SDK.
Next: actual ATX3 typed request creation in committed application event,
protected payload copy, owner/generation/receipt lifetime and safe
failure behavior. Physical HPS boot/mount and USB/FAT32 remain gated.

Final full candidate run repeated the 1,690 case measurements exactly.
All 14 prior native file dispatcher/AFSB/C groups, now with the relocated
loader ROM, have identical data and counters to the DOS2q predecessor
after excluding the expected relocated PC labels. This includes the
real 200,000-clock hold test, 5,000 accelerated timer deadline, lost
timer watchdog, disabled timer, wrong owner/marker/selector and the six
normal frame pairs. See atlas_atx3_loader_bank_tests_v1.json.

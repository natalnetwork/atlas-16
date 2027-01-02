# Atlas BASIC App 0.11: opt-in compact bounds and a shared DRAW

This source-only PC crosscompiler extension emits existing ATX3
instructions and SYS calls. There is no new guest opcode, ROM
routine, HW timing change or physical qualification.

## Compact range checks

`atlas_basic.py --app --compact-bounds source.BAS result.ATX`
opts into a shorter check sequence. Default compilation retains
the previous bytecode. Flip bit 15 on an unsigned index and the
positive bound, then use the existing signed comparison; this
orders both as unsigned 16-bit words and denies negative signed
indices without a separate comparison. Choose precisely < for
array element counts, <= for buffer lengths. Preserve the index
on the stack by checking a duplicate. Each failing check jumps
to one shared app-local invalid-memory trap. The trap never
grants access to native RAM or MMIO, and the existing ATX3
transaction still rolls back its inactive state/frame on fault.

In an equal-input real native event fixture, the paired example
is 619 versus 524 ATX3 instructions (15.35% smaller), 407,154
versus 400,088 native CPU oracle steps (1.74% fewer; includes
unrelated event/runtime work). This is not a board-performance
claim. Exact 0 and maximum inclusive buffer lengths, unsigned
negative and exclusive upper bounds, bad CHR and rollback
tested. Emulator oracle and independent native guest agree.
Three executable weakened range-check variants rejected.

## One common drawing block

`APP BOTH` may use `DRAW BOTH ... ENDDRAW` instead of two
separate drawing blocks. It must not mix this with DRAW TEXT
or DRAW GUI; APP TEXT/GUI cannot use DRAW BOTH. Existing
DISPLAYMODE() tells which coordinates and widgets apply.
GUI-only BUTTON must occur only on the GUI path, e.g.:

```basic
APP BOTH
DIM Y
DRAW BOTH
 IF DISPLAYMODE()=GUI THEN
  Y=50
  BUTTON 8,20,80,25,1,"OK"
 ELSE
  Y=3
 ENDIF
 LABEL 1,Y,"Same program"
ENDDRAW
```

The native UI continues to reject a GUI-only BUTTON when the
actual mode is TEXT; invalid mixed-mode execution rolls back
rather than publishing a partial frame. Source mode selection
does not relax existing widget or coordinate validation. Paired
equivalent simple application: 255 versus 240 ATX3 instructions.
Two compiling source restriction weakenings rejected.

Twelve existing SDK app examples emit the exact previous bytes.
Both old delivered 0.6 and 0.7 kits remain reproducible via the
pinned compiler sources, not relabelled as the new compiler.

Independent four-state native CPU RTL verifies the optimized
bounds and shared drawing fixtures together with the complete
Atlas Sheet events (seven images, 90 events, 35,609,216 retired
instructions including loading/trampolines).

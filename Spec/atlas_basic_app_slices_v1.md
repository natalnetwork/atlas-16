# Atlas BASIC App 0.6 — strict substring operations (SDK 0.27)

Extends the established SDK25 bounded APP string assignment grammar.
The Python and browser crosscompilers emit identical native ATX3.

```text
[LET] dst$ = RIGHT$(src$, count)
[LET] dst$ = MID$(src$, start, count)
```

- RIGHT$ yields exactly count characters from the end of src$.
- MID$ takes a **one-based** start and exactly count characters.
- count is nonnegative, at most LEN(src$); MID$ permits start from
  1 through LEN(src$)+1, provided count fits the remaining span.
  The position LEN+1 is legal only for an empty slice.
- Out-of-range position/length or destination capacity faults with
  native APP_MEMORY (6); destination, prior event state and frame
  remain unchanged. No truncation. SDK25 LEFT$ retains its prior
  nonnegative **clamping** behavior for compatibility.
- Source is a declared string variable; position/count are existing
  numeric expressions. No string expressions nested in slices,
  no appending a slice directly. Assign to a temporary then append.
- Bare declared variables RIGHT$ and MID$ retain their earlier
  interpretation, distinct from a function call followed by "(".
- A self-slice is supported: forward copying from offset >= 0
  into the start of the same region cannot overwrite unread source.
- Numeric argument expressions run before use of shared locals 56–58.
  Bounds are checked before subtracting source length or addressing
  source characters. The existing copier checks capacity and commits
  the new length last. No new RAM, MMIO address, service, ROM code,
  native compiler, or changes to batch BASIC.

## Educational application: LINEEDIT.BAS

Uses one shared S$(24) and zero-based caret P for TEXT and GUI.
ArrowLeft = 256, ArrowRight = 257, Backspace = 8, printable key
32..126. The event handler checks P and capacity. If inserting
at P, saves the unchanged suffix MID$(S$,P+1,LEN(S$)-P) in T$,
keeps the prefix LEFT$(S$,P), appends the new printable character
and then the suffix. Backspace similarly saves the suffix and
shortens the prefix. F1 changes only the representation; the
native ROM TEXTVIEW receives S$ and the same caret. The compiler
does not implement host-owned widgets or a separate text input.

Practical example: Atlas16, caret 7; left twice gives caret 5,
insert X gives AtlasX16, caret 6. Backspace restores Atlas16,
caret 5. Switch GUI, right once and type ! gives Atlas1!6,
caret 7. Both modes show the same state.

APPS27.IMG contains LINEEDIT.BAS and its precompiled LINEEDIT.ATX.
SDK26 diagnostics remain present. Native full-board qualification
is independent; this is a PC SDK with genuine native guest/RTL tests.

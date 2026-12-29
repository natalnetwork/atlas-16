# Atlas BASIC App 0.5 — bounded mutable strings (SDK 0.25)

The offline PC/browser and Python APP crosscompilers emit identical
ATX3 bytecode. The native Hack+ APP VM, event lifetimes, memory map
and ROM widgets are **unchanged**. The native batch BASIC interpreter
is also unchanged. This is not a native source compiler.

## Source language

```text
DIM name$(capacity)          capacity: literal 1..1024
[LET] name$ = atom
[LET] name$ = name$ + append-atom

atom        := "printable literal" | another$
             | CHR$(word-expr) | LEFT$(another$, word-expr)
append-atom := "printable literal" | another$ | CHR$(word-expr)
word-expr   := existing numeric expression | LEN(name$) | ASC(name$)
```

Names are ASCII, case insensitive, with a suffix $ and an explicit
capacity. A numeric scalar or numeric array of the same stem remains
distinct. Strings initialize to empty; writes copy values rather than
aliasing another variable. CHR$ accepts only 32..126. ASC returns
the first printable character (an empty string is invalid). LEFT$
takes at most the requested number of characters, clamps a
nonnegative request to source length, and rejects a negative request.
A result longer than the destination is rejected; it is **never**
silently truncated. Chained concatenation or an arbitrary different
prefix in an append expression is not accepted. Use separate
assignments. Self-append is valid, including NAME$ = NAME$ + NAME$,
provided capacity is sufficient. There is no garbage collector,
implicit numeric conversion, arbitrary string expression, string
array, or new service ID. Existing numeric variables/arrays named
LEN or ASC retain their old interpretation unless a string argument
is explicitly supplied.

In DRAW, LABEL x,y,NAME$ and BUTTON x,y,w,h,id,NAME$ display at most
80 characters. TEXTVIEW x,y,w,h,NAME$,caret obtains the length
automatically, up to 1024 characters; caret is the zero-based
position (0..LEN(NAME$)). The existing numeric
array/explicit-length form is unchanged. LABELU remains numeric.
A variable with larger capacity is accepted, but a draw exceeding
the widget's actual limit faults transactionally. App labels and
textviews still use native ROM rendering and existing frame ownership.

## State allocation and transaction

Each string reserves exactly capacity+1 words in existing APP
memory: one length word followed by capacity character words;
the previous word-memory limit of 2048 still applies. These ranges
are disjoint from arrays, formatter scratch and literal storage.
The compiler's single shared copier uses reserved locals 56–63;
it validates lengths and destination capacity, copies forward,
then publishes the length. The source and destination may coincide
for assignment; self-append reads only the original prefix, and
writes after it. CHR$ uses existing formatter scratch word 0
after checking the numeric value. LEFT$ operates on a checked
source span. Both compilers produce the same control-flow fixups
and reserved scratch usage. No host eval, no new guest API.
Any dynamic violation deliberately faults the VM's app-local
memory operation, never native RAM or MMIO. The native event
transaction leaves previous committed locals, memory and frame
unchanged; no partial display or assignment on failure.
Static errors are rejected before creating executable bytes.

## Example and verification

TEXTIN.BAS is an APP BOTH form with the variable NAME$(24),
a common KEY event for printable text and Backspace (portable code
8), plus GUI button action 1 to empty the field. F1 changes the
display profile without clearing the string state. The same
source is testable directly from the native editor with the offline
browser crosscompiler; TEXTIN.ATX is a precompiled example for RUN
or RUNGUI. See the accompanying BASIC programming manual.

The previous 148 accepted SDK24 APP compiler cases still produce
byte-identical code compared to the frozen legacy JavaScript emitter.
41 new compiler parity cases and 14 invalid cases, 68 actual
native Hack interpreter events including atomic capacity/character/
empty ASC/negative LEFT$ faults, and matching CPU-RTL event tests
cover the state and frame. No physical FPGA qualification implied.

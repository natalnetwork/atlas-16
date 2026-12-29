# AtlasOS SDK 0.2 (existing opt-in ATX2 / API v1 profile)

The shared contract is independent of the source language. Existing ATX1
files and the previously delivered ROMs remain unchanged. The new
experimental AtlasOS ROM profile supports ATX2 and calls four native
services. No physical deployment has been accepted yet.

## Working AtlasPython 0.2 dialect

This is a compiler running on a modern PC or HPS, not CPython on
the Hack+ CPU. The output is a genuine bounded executable for the
native AtlasOS ATX2 interpreter. Supported statements are intentionally
small: import atlasos, assignment of 16-bit integer expressions,
print of an ASCII literal or signed decimal word (newline), exit(word); addition/subtraction
wrap modulo 65536. Three OS query expressions and structured if/else/while are supported. No general functions, full Python objects or host filesystem/network calls yet.
Program source is parsed as data; no Python eval/exec.

    python3 atlas_python.py HELLO.py HELLO.ATX

On Windows use py -3 instead. A new named file is created; no existing
file is overwritten. On the first API-capable AtlasOS ROM, transfer
HELLO.ATX via the normal AtlasFS snapshot, MOUNT then RUN HELLO.ATX.
It prints HELLO ATLAS16, calls atlasos.version(), and returns 42.

## Working Atlas BASIC 0.2 dialect

This small GFA-inspired structured syntax compiles to exactly the same
ATX2 bytecode and existing native OS API as AtlasPython. It is not
GFA BASIC compatible and is not an on-machine interpreter.

    PRINT "HELLO ATLAS16"
    LET RESULT = 41 + OSVERSION()
    EXIT RESULT

Build on a modern PC or HPS with Python 3.10+:

    python3 atlas_basic.py HELLO.BAS HELLO.ATX

Keywords/variables are case-insensitive. LET is optional; assignment
requires a 16-bit integer expression with +, -, unary minus or
parentheses. PRINT accepts an ASCII literal or signed numeric expression and appends LF; EXIT
returns a word. OSVERSION(), OSABIVER() and OSCAPS() map to the same
three existing native queries; ABIVERSION() and CAPABILITIES() are
aliases. See the repository Spec/atlas_basic_01.md for the grammar.
IF/ELSE/ENDIF, WHILE/WEND, PUTC and PRINTU are available in 0.2. No procedures, editor or on-machine compiler yet.

## Atlas C 0.5 cross-compiler and first Jack client

Atlas C 0.5 is a real, deliberately bounded modern-host C subset.
It is not yet full ANSI C, a standard-library implementation, or an
on-machine development environment. Install the optional local parser:

    python3 -m pip install -r requirements-c.txt
    python3 atlas_c.py HELLO.c HELLO.ATX

The compiler parses int main(void), initialized scalar 16-bit locals,
assignment, +/-, bitwise and logical expressions, braced if/else/while/for,
loop break/continue, stand-alone increments, compound assignments, return and
allowed API calls, as data with pycparser.
It never runs C on the host, invokes a C preprocessor, reads arbitrary
headers or evaluates user code. Only the two local AtlasOS include
contracts are recognized. C word arithmetic has explicitly documented
modular semantics, including bounded multiplication, division, remainder and
shifts. An evaluated zero divisor faults without publication. No pointers, arrays, additional functions or general string storage yet.
Only atlasos_print_text accepts an ASCII/LF literal and emits its bytes.
See ../../Spec/atlas_c_03.md, ../../Spec/atlas_c_04.md,
../../Spec/atlas_c_05.md and ../../Doc/AtlasC-Handbuch.md.

    #include "atlasos.h"
    int main(void) {
        int result = 41 + atlasos_version();
        atlasos_putc('A');
        atlasos_putc(10);
        return result;
    }

The output is the same ATX2 form as AtlasPython and Atlas BASIC.
The reference interpreter returns 42 and prints A followed by LF.
A separate first Jack-to-ATX2 client now implements these OS calls; see below. The existing full Jack-to-VM compiler remains a separate tool.

### Experimental graphics reference profile (not the normal ROM)

The opt-in host compilers currently accept the same bounded full-frame
graphics commands. These emit SYS operands 5–9, which the ordinary
API 1.0 ROM correctly rejects. Use only in the explicitly identified
graphics reference and stage test, not on the current hardware ROM:

    python3 atlas_python.py GFXDEMO.py demo-python.atx --graphics-reference
    python3 atlas_basic.py GFXDEMO.BAS demo-basic.atx --graphics-reference
    python3 atlas_c.py GFXDEMO.c demo-c.atx --graphics-reference
    cmp demo-python.atx demo-basic.atx
    cmp demo-python.atx demo-c.atx

The reference interpreter returns typed queued rectangles only after
a successful HALT and PRESENT seal, with no host/device effects.
The test guest ATX stage and trusted executor implement identical
behavior in Hack assembly; actual full native core test passed
12,103,504 checks, full clear and patch, and real modeled pixels.
The opt-in --graphics-api ROM is an experimental kernel linkage;
normal boot artifacts and physical board remain separately qualified.
PC compilation is not an on-machine compiler or interpreter.

Atlas C now uses the declarations in atlasos_graphics_draft.h in its
explicit graphics-reference profile; Jack target calls are AtlasOS.gfxWidth(), AtlasOS.gfxHeight(),
AtlasOS.gfxClear(color), AtlasOS.fillRect(x,y,w,h,color),
AtlasOS.present(). The separate Jack-to-ATX2 front end now implements these opt-in graphics bindings as well.
See ../../Spec/atlas_os_graphics_api_draft.md for precise ABI and
bounds.


### Shared structured control and numeric output (0.2)

Compile LOOPDEMO.BAS, LOOPDEMO.py, or LOOPDEMO.c to ATX2 on the PC.
All produce the same executable, print 12345 and return 42. IF and
WHILE use JZ/JMP with absolute instruction-index fixups. Comparisons
use the existing two's-complement word EQ/LT operations; C unsigned
comparisons transform the sign bit before LT. Runtime budget remains
4,096, console output is transactional.

NUMDEMO prints -32768 and 32768. BASIC PRINT / PRINTU, Python print(word)
/ atlasos.print_u16(word), C atlasos_print_int / atlasos_print_word
share the same inline decimal formatter; it uses existing PUTC
only. It reserves local slots 61–63, so programs using numeric
output have up to 61 user variables. BARDEMO uses a four-iteration
graphics loop; its ATX2 SYS5–9 requires the graphics profile.
See [the 0.2 contract](../../Spec/atlas_languages_02.md).


### First restricted Jack ATX2 client

```sh
python3 atlas_jack.py LOOPDEMO.jack JACK.ATX
```

The optional static subset recognizes class Main/function int main,
scalar var declarations, let, braced if/else/while, do and return.
It supports canonical Jack word operators and whitelisted AtlasOS
version/abiVersion/capabilities, putChar/printText/printInt/printWord
and graphics-reference calls. No arrays, objects, additional functions,
methods, constructors or general String objects. Numeric literals
remain 0..32767 as in Jack; BOOLEAN true is 0xFFFF. This is a
separate host front end, not the original Java Jack-to-VM compiler,
and is not a complete Jack implementation.

The packaged SDK02.IMG contains LOOPDEMO.ATX, NUMDEMO.ATX,
HELLO.ATX and JACK.ATX. Load this image in the existing offline
Exchange Runtime 0.8, Start, MOUNT, RUN JACK.ATX. Result 42,
console 12345. BARDEMO requires the separately qualified
graphics profile. See the restricted grammar in Spec/atlas_languages_02.md.

## Atlas BASIC App 0.3 (isolierter ATX3-Entwicklungsstand)

Neben den bestehenden ATX2-Batchprogrammen können Sie nun interaktive
BASIC-Apps mit APP TEXT/GUI/BOTH und persistenten Ereignisblöcken übersetzen:

```sh
python3 atlas_basic.py --app COUNTER.BAS COUNTER.ATX3
```

COUNTER, BUFFER und ARITH sind eigenständige Beispielquellen.
Die [Sprachreferenz](../../Spec/atlas_basic_app_03.md), die
[Programmiereditor-Konfiguration](../../Spec/atlas_edit_programming_preview.md)
und Kapitel 17.10 im Lehrbuch erläutern den Umfang.
Das separate SDK 0.3 enthält Offline-App-Runtime und AtlasEdit-
Programmier-Vorschau; echter isolierter Hack-CPU-Maschinencode
mit Canvas-Darstellung, keine FPGA-Gesamt-ROM-Freigabe.

## Atlas BASIC App 0.5 — begrenzte Stringvariablen

`DIM NAME$(24)` reserviert eine Längenangabe und 24 Zeichenwörter.
`NAME$="Atlas"`, `NAME$=NAME$+CHR$(65)`, `LEN(NAME$)`,
`ASC(NAME$)`, `NAME$=LEFT$(NAME$,2)` und Kopien aus weiteren
Stringvariablen werden zu bestehendem ATX3 übersetzt. In DRAW
verwenden LABEL, BUTTON und TEXTVIEW dieselben Stringwerte.
TEXTIN.BAS zeigt gemeinsame Tastatureingabe für TEXT/GUI/BOTH.
Die PC- und Browser-Compiler haben identische Semantik;
der native Batch-BASIC-Interpreter bleibt getrennt.
[Exakte Sprachreferenz](../../Spec/atlas_basic_app_strings_v1.md).

### APP runtime diagnostics (Runtime 0.32)
The independent browser preview distinguishes native shell APP ERROR (68)
from APP CLOSED (69). For native VM failure codes 3–9 it displays the
symbolic error (APP_STACK, APP_PC, APP_BUDGET, APP_MEMORY, APP_UI,
APP_MODE, APP_EVENT), numeric status and short explanation. A failure
terminates the isolated preview; reopen or correct the source in the
original editor. The original source and image remain untouched. This
is not a source-line traceback or a new native compiler. APPS25.IMG and
the banked ROM are unchanged.

### APP 0.6 — strict RIGHT$ and MID$ (SDK 0.27)
Use RIGHT$(A$,n) or MID$(A$,start,n) in string assignment.
MID$ position is one-based; empty at length+1 is valid. These
operations are strict, unlike the SDK25 LEFT$ clamp. LINEEDIT.BAS
illustrates middle insertion, Backspace and shared TEXT/GUI caret
with actual native TEXTVIEWs. See Spec/atlas_basic_app_slices_v1.md.

### APP 0.7 — signed decimal conversion (SDK 0.28)
STR$(word-expr) returns canonical signed 16-bit text; VAL(A$)
strictly parses a complete decimal string with optional outer
spaces and sign. Invalid format/range or destination overflow
faults APP_MEMORY (6) transactionally. NUMFIELD.BAS demonstrates
a native TEXT/GUI numerical input form with Enter/Double button.
See Spec/atlas_basic_app_conversion_v1.md.

### APP 0.8 — lexical string conditions (SDK 0.29)
IF/WHILE accept two string variables or literal operands with
six relations; case-sensitive ASCII ordering, shorter prefix
first, no implicit conversion or nested string expression.
MATCH.BAS illustrates an actual dual-mode case-sensitive check.
The consolidated reference is Spec/atlas_basic_app_08_reference.md.

### APP 0.9 — two-span concatenation (SDK 0.30)
A$=B$+C$ or A$="Hello, "+NAME$ combines two literals or whole
variables. Aliased suffix is copied backwards first, then prefix;
existing self-append retained. GREET.BAS demonstrates native
TEXT/GUI greeting; see Spec/atlas_basic_app_concat_v1.md.

### APP 0.10 — signed MOD (SDK 0.31)
MOD shares division precedence, rounds quotient toward zero and
returns the signed remainder of the dividend. Zero faults the
transaction. CYCLE.BAS shows a manual dual-mode seconds counter;
see Spec/atlas_basic_app_mod_v1.md and the consolidated reference
Spec/atlas_basic_app_10_reference.md.

### Atlas C 0.6 (M11d)
CARRAY.c demonstrates an initialized fixed-size local array of
16-bit words, a for loop and numeric output. Bounds are checked
with direct ATX2 locals; no pointer ABI. See Spec/atlas_c_06.md
and the separate Doc/AtlasC-Handbuch.pdf. The standalone C06
offline kit starts from its embedded disk and includes the sources.

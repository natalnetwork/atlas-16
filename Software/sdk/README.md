# AtlasOS API SDK (first, opt-in API v1 profile)

The shared contract is independent of the source language. Existing ATX1
files and the previously delivered ROMs remain unchanged. The new
experimental AtlasOS ROM profile supports ATX2 and calls four native
services. No physical deployment has been accepted yet.

## Working AtlasPython 0.1 dialect

This is a compiler running on a modern PC or HPS, not CPython on
the Hack+ CPU. The output is a genuine bounded executable for the
native AtlasOS ATX2 interpreter. Supported statements are intentionally
small: import atlasos, assignment of 16-bit integer expressions,
print of an ASCII literal (newline), exit(word); addition/subtraction
wrap modulo 65536. Three OS query expressions are supported. No loops,
functions, full Python objects or host filesystem/network calls yet.
Program source is parsed as data; no Python eval/exec.

    python3 atlas_python.py HELLO.py HELLO.ATX

On Windows use py -3 instead. A new named file is created; no existing
file is overwritten. On the first API-capable AtlasOS ROM, transfer
HELLO.ATX via the normal AtlasFS snapshot, MOUNT then RUN HELLO.ATX.
It prints HELLO ATLAS16, calls atlasos.version(), and returns 42.

## Working Atlas BASIC 0.1 dialect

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
parentheses. PRINT accepts an ASCII literal and appends LF; EXIT
returns a word. OSVERSION(), OSABIVER() and OSCAPS() map to the same
three existing native queries; ABIVERSION() and CAPABILITIES() are
aliases. See the repository Spec/atlas_basic_01.md for the grammar.
No loops, procedures, numeric PRINT, editor or on-machine compiler yet.

## Planned Atlas C and Jack compiler bindings

The atlasos.h declarations define the target intrinsic signatures.
They do not yet link against a native compiler runtime. An eventual
Atlas C example is:

    #include "atlasos.h"
    int main(void) {
        const char *s = "HELLO ATLAS16\n";
        while (*s) atlasos_putc(*s++);
        return 41 + atlasos_version();
    }

Jack's future AtlasOS class will map version(), abiVersion(),
capabilities(), and putChar(c) to the same SYS service IDs. The
existing Jack compiler and old native examples do not implement
these new intrinsics yet. Atlas BASIC and AtlasPython are the first
working source-language clients; C and Jack mappings remain targets.

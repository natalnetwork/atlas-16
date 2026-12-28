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

## Atlas C 0.1 cross-compiler and planned Jack bindings

Atlas C 0.1 is a real, deliberately bounded modern-host C subset.
It is not yet full ANSI C, a standard-library implementation, or an
on-machine development environment. Install the optional local parser:

    python3 -m pip install -r requirements-c.txt
    python3 atlas_c.py HELLO.c HELLO.ATX

The compiler parses int main(void), initialized scalar 16-bit locals,
assignment, +/-, return and allowed API calls, as data with pycparser.
It never runs C on the host, invokes a C preprocessor, reads arbitrary
headers or evaluates user code. Only the two local AtlasOS include
contracts are recognized. C word arithmetic has explicitly documented
modular semantics. No pointers, loops, arrays, functions or strings yet.

    #include "atlasos.h"
    int main(void) {
        int result = 41 + atlasos_version();
        atlasos_putc('A');
        atlasos_putc(10);
        return result;
    }

The output is the same ATX2 form as AtlasPython and Atlas BASIC.
The reference interpreter returns 42 and prints A followed by LF.
For Jack, the new API intrinsic binding remains planned:
AtlasOS.version(), AtlasOS.abiVersion(), AtlasOS.capabilities(),
AtlasOS.putChar(c) target the same SYS service IDs. The existing Jack
compiler and old native examples do not implement these intrinsics yet.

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
AtlasOS.present(). The Jack compiler binding remains a target, not implemented yet.
See ../../Spec/atlas_os_graphics_api_draft.md for precise ABI and
bounds.

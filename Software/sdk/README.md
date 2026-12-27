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

## Planned Atlas C and Atlas BASIC compiler bindings

The atlasos.h declarations define the target intrinsic signatures.
They do not yet link against a native compiler runtime. An eventual
Atlas C example is:

    #include "atlasos.h"
    int main(void) {
        const char *s = "HELLO ATLAS16\n";
        while (*s) atlasos_putc(*s++);
        return 41 + atlasos_version();
    }

An analogous Atlas BASIC target syntax (proposal, not an accepted
parser grammar yet) is:

    PRINT "HELLO ATLAS16"
    EXIT 41 + OSVERSION()

Jack's future AtlasOS class will map version(), abiVersion(),
capabilities(), and putChar(c) to the same SYS service IDs. The
existing Jack compiler and old native examples do not implement
these new intrinsics yet. The initial Python dialect is the first
working source-language client, not a promise of all three compilers.

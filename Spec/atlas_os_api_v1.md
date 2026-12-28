# AtlasOS language-neutral system API, v1 (M5-API1)

Goal: a single guest application binary interface for Atlas C,
Atlas BASIC, AtlasPython and Jack. Do not copy the hardware register
map into each language runtime. The guest OS is the implementation,
and compilers emit the same bounded service requests. Atlas C and the separate restricted Jack-to-ATX2 client now have bounded crosscompilers. The first BASIC and Python dialects compile
on a PC/HPS to native guest bytecode; it does not embed CPython.

## Backward-compatible executable version

ATX1 v1 remains byte-exact. The previous ROM and test packages remain
unchanged. An explicit build option --api enables a new interpreter
profile with two accepted magic/version pairs: ATX1/1 and ATX2/2.
ATX2 inherits the existing 16-byte header, 4 bytes per instruction,
16-bit little-endian words, max 1020 instructions, 4096 budget,
64 stack words, 64 zeroed locals and 256-byte transactional output.
Only ATX2 accepts opcode 18, SYS, with a service ID as its operand.
Unknown service IDs, malformed magic/version pairs and malformed
unreachable instructions are rejected before execution. No new
CPU opcodes, hardware addresses or interrupts.

## API 1.0 service table

| Service ID | Name | Stack effect | Semantics |
|---:|---|---|---|
| 1 | ABI_VERSION | → word | 0x0100 (major high byte, minor low byte) |
| 2 | OS_VERSION | → word | 0x0001 (AtlasOS 0.1) |
| 3 | CAPABILITIES | → word | bit 0 = buffered console; remaining bits 0 |
| 4 | CONSOLE_PUTC | ch → | LF or printable ASCII, transactional append |

16-bit words are unsigned, arithmetic modulo 65536. Version queries
push one word and trap on full stack. PUTC consumes one word, traps
on stack underflow, invalid ASCII or output capacity; no status is
returned. Faults discard all buffered output and value. Each SYS
consumes one existing interpreter-budget unit. HALT publishes
output only with exactly one return word. No native program memory
addresses passed to the OS, no raw MMIO API, no host execution.

The native dispatcher preserves the same trusted interpreter workspace;
RAM9234 holds the private format flag. ATX1 v1 SYS is format-invalid.
The default build still uses the original ATX1 source unmodified.
Use --api --shell-run only for the explicit opt-in ROM. The old
physical test ROM is not replaced or approved by these simulations.

## Language mapping

| API | AtlasPython 0.1 (working) | Atlas C (working subset) | Atlas BASIC 0.1 (working) | Jack (working subset) |
|---|---|---|---|---|
| ABI_VERSION | atlasos.abi_version() | atlasos_abi_version() | OSABIVER() | AtlasOS.abiVersion() |
| OS_VERSION | atlasos.version() | atlasos_version() | OSVERSION() | AtlasOS.version() |
| CAPABILITIES | atlasos.capabilities() | atlasos_capabilities() | OSCAPS() | AtlasOS.capabilities() |
| CONSOLE_PUTC | print("ASCII literal") | atlasos_putc(ch) | PRINT | AtlasOS.putChar(c) |

The host SDK emits a normal ATX2 file. AtlasPython compiler parses
an explicitly whitelisted AST; it never runs the source as Python.
The narrow first grammar accepts import atlasos, local assignment,
16-bit integer literals, ASCII string literal print, +/-, unary minus,
three API queries and terminal exit(expression). Missing exit returns
zero. Source bounded to 16 KiB, AST nodes 4096, expression depth 64,
64 locals, emitted code and output capped. No loops, functions,
objects or arbitrary calls yet; these are milestones, not promises.

Atlas BASIC has a small independent line-based lexer/parser and emits
the same ATX2 through the common SDK; see [grammar and limits](atlas_basic_01.md).
OSABIVER()/OSCAPS() are implemented, with ABIVERSION()/CAPABILITIES() aliases.
No change to the API service IDs or physical launcher.

## Further API evolution

Future functions should be capability-discoverable and use explicit
bounded typed arguments and handles rather than guest/native host
addresses. Planned groups: console/keyboard events, file open/read/
close and transactional write/export, clock/timer, 2D graphics/
blitter/sprites, PCM/sound, network sockets via a constrained host
bridge, then memory management and process/app services. IDs for these
groups are not assigned until specified and tested. File/network calls
must not bypass existing AtlasFS mount, host exclusivity or capability
checks; faults must have well-defined publication/transaction semantics.

The [SDK 0.2 extension](atlas_languages_02.md) adds compiled structured IF/WHILE
and decimal formatting using existing ATX instructions and SYS4. No API change.

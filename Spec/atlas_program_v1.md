# Atlas interpreted program format, version 1 (ATX1)

M6p1 is a portable, bounded reference contract for the later guest
program manager, not a new hardware instruction set or native launcher.
The existing CPU fetches a separately loaded ROM; executing an arbitrary
file directly as Hack instructions would require a new trusted loader
and could bypass kernel boundaries. An interpreter in the guest is
preferable: the program cannot address kernel scratch, MMIO or host RAM.
No hardware map or AtlasFS v1 disk format changes.

## File format

An ATX file is at most 4096 bytes (the existing verified guest file
staging limit). All 16-bit integers are little endian, matching the
staging word representation. Header is exactly 16 bytes:
| Offset | Value |
|---|---|
| 0 | ASCII ATX1 (4 bytes) |
| 4 | version = 1 (u16) |
| 6 | header length = 16 (u16) |
| 8 | instruction count = 1..1020 (u16) |
| 10 | entry index, less than count (u16) |
| 12 | instruction budget = 1..4096 (u16) |
| 14 | flags = 0 (u16) |

File length must equal 16 + 4 * count; no padding or trailing data.
Each fixed-size instruction is two u16 words (opcode and operand).
Validate all instructions, including unreachable ones, before starting.
Targets are absolute instruction indices, never byte/word addresses.
Unknown opcodes, nonzero reserved operands, out-of-range local
indices/targets or invalid header are format errors. AtlasFS v1 already
verifies the entire file checksum; ATX1 is not an authenticity format.

## Execution

16-bit wrapping unsigned stack values; signed comparison interprets
two's-complement. Stack capacity 64 words, private zeroed local array
64 words, output buffer 256 ASCII bytes. No addresses, I/O ports, host
calls, files, dynamic allocation or recursion. Each instruction
consumes one unit of the header budget (including HALT); exhaustion,
fallthrough, underflow, overflow, invalid character or invalid HALT
depth discard all output. Repeated runs start fresh. The host oracle
returns only a value, buffered output and used instruction count on a
successful HALT. The guest will publish buffered output only on success.

| Opcode (decimal) | Mnemonic | Operand | Stack effect / description |
|---:|---|---|---|
| 0 | HALT | 0 | requires exactly one value; returns it |
| 1 | PUSH | literal u16 | -> value |
| 2 | DROP | 0 | a -> |
| 3 | DUP | 0 | a -> a a |
| 4 | SWAP | 0 | a b -> b a |
| 5 | ADD | 0 | a b -> a+b modulo 65536 |
| 6 | SUB | 0 | a b -> a-b modulo 65536 |
| 7 | AND | 0 | a b -> a AND b |
| 8 | OR | 0 | a b -> a OR b |
| 9 | XOR | 0 | a b -> a XOR b |
| 10 | NOT | 0 | a -> bitwise complement |
| 11 | EQ | 0 | a b -> FFFF if equal, else 0 |
| 12 | LT | 0 | a b -> FFFF if signed a < signed b, else 0 |
| 13 | JMP | index | unconditional jump, no stack change |
| 14 | JZ | index | pops a; jump if a=0, else advance |
| 15 | LOAD | 0..63 | -> local[index] |
| 16 | STORE | 0..63 | a -> writes private local[index] |
| 17 | PUTC | 0 | a -> append LF(10) or printable ASCII(32..126) |

Errors: ATX_FORMAT (including unreachable malformed instructions),
ATX_STACK, ATX_PC, ATX_BUDGET, ATX_OUTPUT. All failures produce no
published result or output. At each step first check PC range and
budget (PC first), then the instruction stack preconditions, then
output validity/capacity. No instruction executes after a fault.

## Staging plan

- M6p1: independent pure host reference `Tools/atlas_program.py`,
  `decode(image: bytes)` and `run(image: bytes)` with explicit errors;
  tests for exact format, all opcodes, bounds, signed/wrapping math,
  loops, output atomicity, and deterministic repeated execution.
  No guest execution yet.
- M6p2: reserve an opt-in guest workspace (within application region
  RAM9216..16383; no change to other profiles), validate the full staged
  file and run the actual interpreter using native Hack instructions.
  Use the host model as independent oracle.
- M6p3: integrate RUN canonical-name with existing AtlasFS mount, lookup,
  verified file read and guest console; run input/output and failure
  cases on actual RTL and functional runtime. No host code execution.
- Subsequent BASIC can target the format or a later explicitly versioned
  extension. A bytecode compiler, file writes and native ROM loading
  are separate work.

## M6p2 guest implementation status

The optional `--program` ROM appends `Software/os/atx.asm` to the
unchanged shell-dir ROM. Trusted entry ATX_RUN consumes filesystem
status 12 (verified data), size RAM131 and staging RAM4096..6143.
RAM9216 is a trusted caller return PC, not an ATX-controlled address.
Status/result/count/step count are RAM9217..9220, workspace ends at
9663. Only status 1 publishes the buffered output and result; failures
2..6 correspond in order to FORMAT, STACK, PC, BUDGET, OUTPUT.
Full opcode validation before execution and bounded memory passed
196 host CPU-oracle and real CPU RTL cases. Caller must keep staging
immutable during execution. Native shell dispatch/verified RUN and
full board simulation remain M6p3.

## M6p3 RUN integration

Optional `--shell-run` invokes ATX_RUN only after the actual verified
file read, shares filename validation with TYPE, and streams
successful output through the console. Shell state 9 consumes
one byte per renderer handoff, and status tail reports hexadecimal
return value; ATX faults publish no program bytes. Separate script
tests actual instruction execution and real embedded runtime.

## Later opt-in ATX2 profile
The existing v1 format and default native ROM remain unchanged.
A separate opt-in interpreter profile accepts ATX2/2 with SYS18 and
a versioned language-neutral API; see atlas_os_api_v1.md.

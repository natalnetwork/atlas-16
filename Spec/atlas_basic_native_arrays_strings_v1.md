# Atlas BASIC native arrays and immutable string values (SDK0.13 preview)

Opt-in banked BASIC interpreter extension only. The delivered SDK0.11 flat
ROM and SDK0.12 banked artifacts remain unchanged. No board, physical
partition or physical MMIO allocation is part of this source-only profile.

## Grammar and semantics

* `DIM A(n)`: size n from 1 to 32, exactly as the established App BASIC
  count convention (not inclusive upper bound). Expression evaluated
  before mutation. Each of 26 array names A..Z is independent of the
  same scalar; initially undimensioned. DIM resets all 32 cells to zero.
  Re-DIM allowed, including inside reached structured statements.
* `A(index)=expr`, `LET A(index)=expr`, and `A(index)` as a numeric
  factor. Index expressions can nest, use arithmetic, LEN and other
  arrays. Valid signed index 0 <= i < declared count. Undefined array
  status 4; invalid size/subscript status 10. Bounds checked before
  computing the physical local RAM word. No mutation on failed RHS,
  target or declaration. Variables, expressions, integer arithmetic,
  control flow and output limits otherwise retain the current ABI.
* `A$="literal"`, `LET A$="literal"`, `A$=B$`, `PRINT A$`, numeric
  factor `LEN(A$)`. 26 independent string variables, undefined status 4.
  Strings are references to immutable literal spans in the file source
  with value-copy assignment, not mutable text buffers. Empty string
  has tag 1. PRINT snapshots a pointer/length into immutable source so
  later assignments cannot change prior buffered output. LEN counts
  decoded ASCII characters, i.e. doubled quote pair as one. Literal
  length bounded by 128-character line. No concatenation, INPUT,
  string comparisons, string arrays, computed character allocation,
  arbitrary string indexing or native APP syntax. App crosscompiler
  remains unchanged; its existing DIM accepts up to 1024 cells, its
  text uses literal and word-buffer APIs, not native A$.

## Exclusive foreground memory

AtlasFS file packing is expanded first to immutable source 256..2303.
BASIC owns 4096..6143 staging only while no application/FS transaction is
active; directory cache 6912..9215 and font metadata restored unchanged.
New array block 4864..4889 = length (0 undefined); 4890..4895 LHS/index
scan and return scratch; 4896..5727 = 26 * 32 cells, address
4896 + 32 * (letter-'A') + index. 5728..5753 string pointer, 5754..5779
raw length+1 (0 undefined), 5780..5805 decoded count, 5806..5811 string
LHS/descriptor/quote pair scratch. Initial tag/length reset occurs only
after successful structural prepass. There is no data addressed by raw
BASIC pointers.

Expression shunting-yard uses operator 256+id as nested array-parenthesis
barrier. Closing marker resolves and replaces its index stack top.
LHS scan locates matching parenthesis without reading past validated line;
temporarily sets expression length to the bounded substring and restores
length/cursor even on failure. DIM checks syntax and count before commit.
String assignment commits its descriptor only after complete validation;
the string PRINT type passes absolute pointer to shared atomic output
tag mechanism, while literal PRINT uses the line-relative descriptor.

## Editor quick-test path (PC emulator only)

User presses BASIC testen in the verified resident AtlasEdit (BASIC profile
in TEXT or GUI). A read-only native document/frame/actual code identity
snapshot is copied into a single-file canonical AtlasFS memory image
RUN.BAS. A second instance of the same linked guest CPU/ROM boots, issues
native MOUNT and BASIC RUN.BAS through keyboard; the native console entry
provides transcript bytes before hardware scroll. Bound 200M guest
instructions and 9000 output bytes, cooperative cancellation; main guest,
document, cursor, original image and active mode never modified. No
host BASIC evaluation, no host file or network access. The result is a
snapshot and not a save operation. Ordinary BASIC FILE.BAS still runs in
the primary guest.

## Acceptance

Actual synchronous CPU+overlay RTL: 467 programs (including 127 added
array/string cases), 16919178 clocks, 8459589 retirements, 1829254 guarded
reads/868773 writes, 7049 checked index words and 147456 verified staged
load checks. Tests poison new workspace each run, verify exact committed
output and source integrity. Native source/model tests cover nested
indices, all 26 names, signed bounds, re-DIM, aliasing, length, doubled
quotes, undefined variables, invalid syntax, atomic failure, old features.
Real Chromium: typed Hello World and tested TEXT and GUI, error/cancel,
primary editor snapshot and image unchanged; non-BASIC profiles disabled,
zero external/JS requests. Independent Python canonical single-file
image matches sandbox constructor, 64-line exact native transcript,
atomic error and cancel. LEN recognized through updated JSON-derived
BASIC/L1 ASP1 profile; other profiles byte-identical.

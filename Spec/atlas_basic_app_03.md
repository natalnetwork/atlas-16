# Atlas BASIC App 0.3 — scope and implementation plan

Independent, case-insensitive, GFA-inspired ATX3 app dialect. Preserve the
released ATX2 batch compiler and its syntax. A PC/HPS Python crosscompiler
parses source as data, emits only the existing validated ATX3 instruction
and service set. No Python eval, raw MMIO, OS files, or native compiler.
The same native isolated Hack event core executes all apps; the combined
OS, real pixel renderer, file save, and native BASIC compiler remain open.

## Planned source contract
APP TEXT, GUI or BOTH is mandatory first non-comment line. Persistent
DIM scalar declarations and DIM array(size) before event/render sections.
Optional unique ON START/KEY/ACTION/MODE ... ENDON, then exactly the DRAW
TEXT/GUI ... ENDDRAW sections selected by profile. A common event handler
executes before the appropriate draw, BEGIN/PRESENT/YIELD are generated
automatically. Source declares labels, numeric labels, text views and
buttons; actual common widgets belong to the OS, not each app.

16-bit modular words, signed comparisons, positive array sizes, checked
array indexes/lengths, zero-initialized state at START. Decimal and
named mode/event constants, word arithmetic + - * (bounded native
16-bit multiplication), bitwise AND OR XOR NOT; IF/ELSE/ENDIF,
WHILE/WEND, inclusive ascending FOR ... TO ... NEXT with frozen signed
bound and no wrap. No implicit variables, source eval, unchecked address
arithmetic, indirect jumps, string objects, division, STEP or GOTO.
Literal strings and explicit bounded character buffers. LABEL accepts
literal or signed word; LABELU unsigned word; LABELBUF and TEXTVIEW can
read array slices with checked length. BUTTON literal label in GUI only.
The accepted syntax and exact limits are documented with actual tests.

Steps: (1) examples and tests red; (2) parser, checked code emitter and
CLI; (3) independent Python frame/rollback test and exact real CPU
RTL execution of compiled app bytecode (not hard-coded preview);
(4) document grammar, type/ABI/resource limits and examples. Next
stage reusable app preview/package, highlighting and autoindent.

## Exact implemented grammar

Identifiers and keywords are ASCII case insensitive; identifier starts
with A–Z, continues A–Z/0–9/underscore, max 32, no reserved names.
One statement per line, spaces/tabs, blank lines, whole-line REM or
apostrophe comments. No inline comments, separators, line numbers.
Numbers decimal 0..65535; unary minus wraps. Double-quoted ASCII
literals use doubled quotes. Source <=16,384 ASCII bytes, 4,096 tokens.

```text
program = APP profile, { dim }, { on-section }, draw-section, [draw-section];
profile = TEXT | GUI | BOTH;
dim = DIM name, ["(", decimal, ")"];
on-section = ON (START|KEY|ACTION|MODE), block, ENDON;
draw-section = DRAW (TEXT|GUI), block, ENDDRAW;
block = { assignment | if | while | for | widget };
assignment = [LET], name, [ "(", expression, ")" ], "=", expression;
if = IF condition THEN, block, [ELSE, block], ENDIF;
while = WHILE condition, block, WEND;
for = FOR scalar "=" expression TO expression, block, NEXT scalar;
condition = expression, [ ("="|"<>"|"<"|"<="|">"|">="), expression ];
expression = xor-expression, { OR xor-expression };
xor-expression = and-expression, { XOR and-expression };
and-expression = sum, { AND sum };
sum = product, { ("+"|"-"), product };
product = factor, {"*", factor};
factor = decimal | scalar | array "(" expression ")" | constant |
         query "(" ")" | "-" factor | NOT factor | "(" expression ")";
widget = LABEL x "," y "," (literal|expression)
       | LABELU x "," y "," expression
       | LABELBUF x "," y "," array "," length
       | TEXTVIEW x "," y "," w "," h "," literal "," caret
       | TEXTVIEW x "," y "," w "," h "," array "," length "," caret
       | BUTTON x "," y "," w "," h "," action "," literal;
```

All names used as variables must be declared with DIM. Each scalar is
zero at START, persists across successful events. Arrays have fixed
1..1024 words per declaration, accessible by zero-based checked
index; all arrays/literals/scratch together <=2048 words. Negative or
out-of-array index/length faults the event (APP_MEMORY) including when
the computed address would otherwise land inside a neighboring object.
A label copies up to 80 chars, text view 1024, each at service call.
Literal strings are printable ASCII only; buffers hold words, but
native UI rejects nonprintable words (LF permitted only text view).
String objects, inline comments, functions/subroutines, division,
STEP, descending FOR and unrestricted GOTO are not supported. Explicit
ascending FOR captures its end value once after initializing the
loop scalar, executes when signed scalar <= end, and exits at/beyond
end without increment overflow. Signed start > end executes zero
iterations; body modifications to scalar are visible to loop control.
FOR nesting max 4, general control depth 32, expression nesting 48;
52 scalar slots, four FOR slots, eight shared multiplication/format
scratch slots; guest stack64 words at runtime. ATX3 actual instruction
count <=1018, binary <=4096 bytes; budget default32767 or --budget 1..32767.
Multiplication uses 16 bit-mask iterations and modular addition,
no host arithmetic execution. Signed LT, raw equality; bitwise
operators use whole words, not short-circuit predicates.

Constants TEXT=1 GUI=2 BOTH=3 START=0 KEY=1 ACTION=2 MODE=3
TRUE=65535 FALSE=0. Queries EVENTKIND(), EVENTVALUE(), DISPLAYMODE()
return native SYS32,33,34. Key ASCII 32..126, BS8 LF10,
LEFT256 RIGHT257 HOME258 END259 DELETE260 UP261 DOWN262.
ACTION authorized by a nonzero button ID in prior GUI frame; START
and MODE value zero. No ACTION handler for TEXT-only apps. All
sections unique. Required DRAW per profile. Handlers run before draw
on every event of matching kind; DRAW can contain ordinary control
and assignments but idiomatic code mutates document state in ON.
UI statements only in DRAW, BUTTON only DRAW GUI. Compiler automatically
emits SYS35/39/YIELD; the native runtime atomically commits state and frame.
Coordinates bounds TEXT106×34, GUI854×480, half-open rectangles;
maximum 32 items, one view and unique nonzero button IDs. Numeric LABEL
formats signed word incl -32768, LABELU unsigned 0..65535. Shared
formatter emits into six scratch memory words; copied labels remain
unchanged when later labels reuse scratch. Actual code is a shared ATX3
formatter reached by static jumps and explicit return dispatch, not host
printf; widget descriptor generation is ROM-native.

## Run and reproduce

```sh
python3 Software/sdk/atlas_basic.py --app Software/sdk/COUNTER.BAS COUNTER.ATX3
python3 Software/sdk/atlas_basic.py --app Software/sdk/BUFFER.BAS BUFFER.ATX3
python3 Software/sdk/atlas_basic.py --app Software/sdk/ARITH.BAS ARITH.ATX3
python3 Tools/build_atlas_app_runner.py AtlasApp-Runtime.html
```

Open the HTML locally in browser, choose an embedded example or select
the compiled ATX3 file. Counter +/- adjusts signed count in either mode;
GUI button actions use prior-frame ID authorization. BUFFER renders a
real array-backed view and a letter replaces the second character.
ARITH produces -32768, 65535, 5, -5, 1, 10. The HTML emulates native
Hack instructions; Canvas draws the immutable frame. It is not the
combined AtlasOS guest or physical FPGA video. Compile to a new file
(exclusive creation, never overwrite); errors include source line for
invalid grammar, compile capacity messages, or native APP_* runtime
status. --app and --graphics-reference are mutually exclusive.
No --app means the unchanged ATX2 batch compiler.

Tests: 18 malformed source cases + four invalid budgets and exclusive
CLI output; 41 actual compiled native Hack events across 26 images,
5,746,445 oracle CPU instructions, including signed arithmetic, buffer
isolation/rollback, frozen FOR bound, mode/button dispatch and budget
abort. Actual CPU RTL 6,444,390 retired instructions incl loads/trampolines,
exact published state/frame. Offline Chromium test loads real compiled
custom ATX3 file, invalid file preserves previous app, empty frame,
profile guards, keyboard focus, buttons and mode transitions. Legacy
BASIC/control flow/numeric print regressions pass. Native renderer,
combined ROM/RAM placement, source-level On-Target compiler/interpreter,
file save and more complete language features remain separate milestones.

## App 0.4 extension (M8-BASIC-APP4, SDK0.7)
The previous 0.3 grammar remains valid and programs without the new
syntax retain their emitted code. The product grammar accepts / at
multiplication precedence, left associative, signed division truncated
toward zero, word wrap on -32768/-1. The compiler emits a shared
sixteen-round restoring divider with statically patched return
dispatch, no new guest syscall or instruction. A zero divisor aborts
the event as APP_MEMORY; committed state/frame remain unchanged.

FOR accepts optional STEP expression, evaluated once after start and
bound; explicit nonzero positive and negative signed step supported.
The end and step are frozen. An initially out-of-range loop runs zero
times. Reaching/crossing bound, signed overflow, or prospective
overshoot ends the explicit-step loop without writing the next value.
Zero step faults the event as APP_MEMORY. Four step slots in private
app memory 6..9 only in sources using STEP; compiler's existing 52
scalar and four loop bounds remain; format and arithmetic scratch
reused serially. 37 images/58 actual CPU RTL events pass. See
the German full implemented-dialect companion in
[AtlasBASIC-Programmierhandbuch.md](../Doc/AtlasBASIC-Programmierhandbuch.md).

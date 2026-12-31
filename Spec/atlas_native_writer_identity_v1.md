# DOS2bd — exact native identity of loaded SDK Writer

A filename, ABI-valid bytecode or guest-supplied digest is not executable
identity. For the cold native document capture, this test-only profile
compares the **actual loaded bytecode** to the known, exact Writer image
produced by `editor_image(writer=True,seeded=True,writer_fonts=True)` in
the SDK overlay builder. The reference is pinned to 2,960 bytes (1,480
words), SHA-256
`b9eb5798333e3605aa775866e546ec76a5bc91cdb3ed0bb5448cec801af7ab35`.
If the implementation changes, the generator refuses to regenerate until
the identity and memory layout are deliberately reviewed. No external
expected-data table or guest pointer is used.

## Exact, compressed comparison

The header is compared first. The remaining known 16-bit words are
grouped by *expected* literal value. For a group expected to contain v,
bitwise OR and bitwise AND both equal v **if and only if every word is v**:
for each bit, an OR of 0 proves that no word sets it, while an AND of 1
proves every word sets it. Zero-valued groups need only OR=0; small groups
or literals are directly compared instead when that uses fewer ROM words.
This is not a lossy checksum; multiple balanced changes cannot evade the
comparison. Actual source addresses are the 1,480 fixed copied-image
words in RAM14752..16231, not external memory or the original loader's
staging area. The routine checks loader-success word 2785 and reads the
code only; it performs no memory writes and yields D=1/0 at its fixed
return. The identity only describes the exact bytecode while trusted
serialized kernel execution prevents modification. It does not by itself
authenticate the hardware or authorize a filesystem operation.

A straightforward direct proof would require 7,686 instructions including
entry/return, whereas the generated grouped proof requires 6,346 words
(12,692 bytes, 1,340 words or about 17.4% less ROM), with 2,077 bounded
code reads. It takes 6,346 retired instructions in the standalone CPU
fixture; this is intentionally a **cold save check**, not a per-key path.

## Actual linked profile

The exact prior DOS2aa IR2 image is pinned to
`9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b`.
`atlas_dos_native_check.build(...,writer_identity_candidate=True)` adds a
private fixed common cold entry and page6 verifier. Its checked gate
stores the original instruction selector and redundant complement,
verifies role/selector, mode, owner/high-water/authorization, actual app
phase, loaded and committed status, idle file/owner/BASIC markers and
allowed IRQ state. It records owner/mode/state bank, rechecks after the
proof, validates result and restores/readbacks original selector; the
result is returned in D at a fixed continuation **after** temporary
words 3760..3763 and gate scratch are cleared. There is no persistent
identity bit that could be reused by a different owner. Invalid scope
fail-stops and clears the result; a valid context with wrong executable
returns D=0 with selector restored. No guest SYS route and no existing
event path is changed. The actual modal profile is not combined with
this file-service profile; these temporary words still need an exclusive
native capture lifetime/allocation proof before production.

Linked candidate SHA-256
`c33598c1555e573907bc5626c81a7e6ec7259619f2bf05526d6cb17c23cd2873`.
Common ROM 24,174→24,314/24,576 words (262 remain); page6
695→7,389/8,192 words (803 remain). The explicit good-context cold
identity call uses 6,813 retires; at two clocks/instruction, 50 MHz,
zero additional waits, ~272.5 µs theoretical, not board measurement.
No extra guest instructions on ordinary paired Writer TEXT events.
For additional cold capture code consider other banks rather than fill
common/page6 beyond their measured limits.

## Reproduction

```
python Tools/test_atlas_native_writer_identity.py --iverilog-root PATH
python Tools/test_atlas_native_writer_identity.py --iverilog-root PATH --quick --mutation drop-and
python Tools/test_atlas_native_writer_identity.py --iverilog-root PATH --quick --mutation drop-or
python Tools/test_atlas_native_writer_gate.py --font PATH/FreeSans.ttf
```

First test: actual synchronous Hack CPU and actual native banked loader
with the current SYS checker bound. Three loader-valid images (genuine,
old seeded and unseeded Writer); 1,493 proof cases including alteration
of each individual code word, high-bit variants and invalid loader flag.
Successful read coverage matches each expected count. 9,396,206 model
clocks, 4,698,103 retires, 1,508,964 bounded code reads. Independently
compiled omitted-AND and omitted-OR mutations each accept incorrect code
and are rejected by the test. The negative stub fails genuine identity.

Linked instruction-reference test: actual current Writer launch and
app owner issue in the real linked image; fixture supplies already
verified owner grant/initial render epilogue for the test. The same
`WRITER.ATX` name is used for wrong images. 22 cold gate cases including
actual selected-byte mutations, both old images, invalid owner/high,
mode/classic/phase/grant/pending/staging/BASIC/bank/gate/scratch. 12
ordinary key/render-epilogue pairs between explicit predecessor and
candidate have identical retirements and complete bank state. This is
not a full physical renderer, HPS boot or native SAVE acceptance.

Next: consume the exact code proof inside a single trusted cold native
save lifetime with nonreusable version and protected snapshot source;
no ordinary event route or user-visible save until actual authenticated
provider and verified scrub/release are delivered. The actual ongoing
AFSM TimingFix R4 kit and current active ROM are unchanged.

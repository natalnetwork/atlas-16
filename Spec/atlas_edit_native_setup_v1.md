# AtlasEdit native setup foundation: ASW1 and ASC1

This is the first **isolated** native word classification and theme
validation step, not the existing host programming editor preview,
not yet a complete lexer or an editor change. The same editable
atlas_edit_languages.json remains the source of truth. No dynamic
source evaluation, script, regex execution, includes or URLs in the
native formats. The PC preparer selects an extension and produces
small little-endian word tables; the Hack CPU executes membership
and validation in real RTL. Native file loading, full line lexer and
in-place application of setup remain separate steps.

## ASW1 selected identifier list

Compile one filename-selected profile:

    python3 Tools/atlas_word_setup.py Software/apps/atlas_edit_languages.json PROGRAM.BAS WORDS.ASW

Header (six 16-bit words): 0x5341, 0x3157, version=1, case fold 0/1,
record count 0..128, total words 6..2048. Record: class, length 1..64,
one ASCII identifier character per word. Class 1 keyword, 2 builtin,
3 constant, 6 line-start comment word. Unknown extension selects an
empty plain table. Matching is exact, no prefix matching.
Ordering is line-start comment words first, then keyword, builtin,
constant; first applicable match wins. Comment word applies only
when the caller's lineBlank flag is true. The preparer deduplicates
words preserving same priority as browser lexer, supports edited
extension/words in JSON and rejects bad identifiers or conflicting
extensions. It validates only the data used by this subset; complete
JSON schema validation remains in the existing browser editor.

Native WORD_CLASS validates the entire binary on each call,
including malformed later/unmatched records. It never writes table
or token. ASCII-folds only lowercase a-z when requested; requires
valid identifier grammar. Result 0 plain, 1/2/3/6 class; status 1
success, 2 invalid, previous committed class unchanged on error.
Isolated work area table 4096..6143, token 6144..6207; 6220 table
word count, 6221 token length, 6222 lineBlank (0/1), 6223 return
PC, 6224 status, 6225 committed class, scratch 6226..6246.
This overlaps current application staging. No normal ROM or guest
memory map allocation until relocation/ownership is resolved.

Default profile counts/words: BASIC 54/400, Python 34/261, C 35/382,
Jack 36/296, Hack Assembly 33/159. Large user-edited lists beyond
128 records or 2048 words reject instead of truncating. Revalidating
a whole word table on each identifier is deliberately conservative
and potentially too slow for dense interactive text; future load
validation plus protected immutable table and fast lookup can avoid
repeated validation without trusting app memory.

## ASC1 theme

    python3 Tools/atlas_native_edit_colors.py Software/apps/atlas_edit_languages.json THEME.ASC

Exactly 20 words, header 0x5341, 0x3143, version=1, count=8.
Eight TEXT palette indices, then eight RGB332 GUI color codes in
the order plain, keyword, builtin, constant, number, string,
comment, operator. Each editable #RRGGBB maps deterministically to
nearest representable RGB (squared distance, lowest-index tie).
TEXT uses the actual fixed 16 colors from atlas_720_text_mode.sv;
GUI uses all 256 RGB332 values with the native bit expansion.
The former is a palette index, the latter a pixel value; no claim
of arbitrary 24-bit text colors. Default yellow text maps to index14.
Native THEME_VALIDATE checks exact length, header and every TEXT/GUI
range, never writes theme, no publication. Same table base 4096,
length 6220, return 6223, status 6224, scratch 6226. Caller must
publish verified colors in a protected setup only after success.

## Actual tests and integration scope

- test_atlas_native_word_class.py --rtl: 1270 actual CPU RTL cases,
  19,372,585 retires, 3,808,923 guarded reads, 1,819,178 guarded writes,
  313 ROM words including test trampoline. Five profile families,
  case variants, unknown words, line blank, edited keyword and
  extension, malformed table, invalid token, failed publication.
- test_atlas_native_edit_colors.py: 272 canonical palette colors
  (256 RGB332 + sixteen TEXT), 16 configured categories, custom and
  invalid themes, RTL palette identity.
- test_atlas_native_theme_validate.py --rtl: 41 actual RTL cases,
  6205 retires, 1160 guarded reads, 364 writes. 79 ROM words including
  test trampoline. Invalid headers/length and every out-of-range color.
  Uses the existing shared testbench fixture.

Next: full source line scanner with configurable string/comment/block
state and numeric syntax, protected setup load/selection and cached
token spans. Preserve source/caret; syntax should be shared ROM UI
service not per-app code, TEXT uses attribute nibbles and GUI existing
glyph color, both from same lexical class spans. Automatic indentation
uses classified non-comment/non-string tokens and config rules. Add
guest document filename/file service, transactional setup replacement,
native editor renderer tests and combined ROM/RAM budget (689 words
in the current union, insufficient for complete native service).
Current SDK 0.5 still uses host programming assistance and native
guest text editor without highlighting. No physical MMIO allocation.

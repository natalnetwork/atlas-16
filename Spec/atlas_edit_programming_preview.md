# AtlasEdit programming preview: language setup v1

The native Hack+ editor app remains unchanged: document/caret/keys live
in real isolated ATX3 guest state. This opt-in browser presentation adds
PC-side programming assistance. It never writes directly into guest app
memory: imports, Tab and smart Enter send actual KEY events; the guest
performs every insertion/removal. Syntax colors are Canvas host rendering
of the guest's published text view. These are not yet ROM-resident lexer,
native file I/O, native compiler or FPGA pixel color services.

`Software/apps/atlas_edit_languages.json` is the editable setup data (UTF-8
JSON, max 65,536 bytes), with default profiles for installed language
families: Atlas BASIC (.bas/.basic), AtlasPython (.py), Atlas C
(.c/.h/.cc/.cpp), Jack (.jack) and Hack assembly (.asm). Unknown
extensions use plain text. File extensions are case-insensitive; a manual
filename edit reselects profile without modifying the document.
Highlighting broader syntax is not a claim that every keyword is
implemented by that compiler.

Setup schema:
- version=1; both colors.text and colors.gui supply #RRGGBB for each
  plain, keyword, builtin, constant, number, string, comment, operator.
- languages: exactly one known ID of the five, user-editable name,
  distinct extensions, caseInsensitive Boolean; words.keyword/builtin/
  constant lists of identifiers.
- comments.line literal delimiters up to 4 chars; comments.lineWords
  whole-line words (after whitespace); comments.block literal open/close
  pairs; no nested block comments. strings.quotes single-char delimiters,
  multiline triple delimiters, escape none/double/backslash. numbers.hex
  and numbers.suffix limited literal rules.
- indent.kind explicit/colon/braces/none; size 1..8; open/close/middle
  keyword lists, optional ifEnd word for BASIC IF. No regex, executable
  scripts, includes, URLs or dynamic evaluation in setup. Unknown kinds,
  duplicate extensions/IDs, missing profiles and malformed colors/rules
  rejected before applying, retaining last valid setup.

Enter at end of line: BASIC explicit block depth (ON/DRAW/IF THEN/
WHILE/FOR, ELSE, ENDON/ENDDRAW/ENDIF/WEND/NEXT), C/Jack brace balance;
comments and strings are ignored. Python adds indentation after colon
block openers and provides lexical ELSE/ELIF outdent assistance (not a
Python parser). Tab inserts spaces to next indent stop; Shift+Tab
outdents the line. Midline Enter preserves current line indentation
without rewriting its prefix. Plain/Hack retain leading spaces. User can
disable autoindent. Edit sequence uses actual guest arrow/delete/space/
enter events. If full document capacity would be exceeded, plain Enter
is attempted rather than partial automatic indentation.

Load PC source through local file chooser; validate normalized ASCII
(CRLF -> LF, tabs -> configured number of spaces) within 1024 characters.
Invalid import leaves original document untouched. A successful import
creates new guest app state in current profile/mode. Export is a PC
download with the chosen filename, not AtlasFS. Setup can be exported,
edited and reimported without resetting the document. Browser focus
captured for valid editor keys, with native controls protected.

Tests: five lexical profiles and extensions including uppercase, line/
block/triple-string escapes/comments, configurable keyword/extensions,
invalid setup rejection, BASIC/Python/C/Jack indent and Hack/plain,
initial cursor and exact THEN token; real Chromium test imports Python,
automatic BASIC/Python indentation, mode switch, custom setup and
filename, rejects invalid/oversized files/setup while preserving state,
exports source, document-body arrow focus without scroll. Later stage
must migrate the configuration/storage/highlighting and indent services
into AtlasOS/ROM-compatible interfaces; no per-app widget implementation.

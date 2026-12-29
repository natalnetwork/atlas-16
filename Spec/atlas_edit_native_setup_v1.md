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

## ASL1 full literal document lexer

Tools/atlas_lex_setup.py produces ASL1 (100 words) followed by ASW1,
from one filename-selected JSON profile. Header words: magic AS L1,
version 1, exact rules length100, line delimiter count 0..8, block
pair count 0..4, ordinary quote mask (double=bit0/apostrophe=bit1),
triple quote mask, escape 0 none/1 doubled/2 backslash, hex 0/1,
number suffix bitmask u/U/l/L, exact ASW1 word count. After header
12 words, eight 5-word line delimiters and four 10-word block pairs,
each literal length1..4 and four ASCII character words with zero
padding. Unused descriptors and final eight reserved words zero.
No arbitrary regex or executable configuration.

Native DOCUMENT_LEX validates all rule descriptors and complete
ASW1 even for an empty source, then source ASCII (printable plus
TAB/CR/LF) before building class spans. Literal precedence matches
existing JS lexer: ordered block then line comments, triple before
single quotes, configured escaping, exact word and line-start
comment rules, decimal/hex with valid prefix and configured suffix,
operators. Unterminated block/triple strings extend through EOF;
ordinary quote stops before LF. Full-document state, maximum1024
words; no mutation. Class numeric order plain0, keyword1, builtin2,
constant3, number4, string5, comment6, operator7. On invalid input,
prior published classes and count unchanged. Isolated rules6400..6499,
source7168..8191, work classes8192..9215, published9216..10239.
6510 ASW1 length,6511 rules length,6512 source length,6513 return,
6514 status,6515 published count; scratch6500..6504,6516..6559.
Uses WORD_CLASS with private token buffer; no native renderer binding.

## ASI1 indentation planner

Tools/atlas_indent_setup.py compiles one selected profile. Header
magic AS I1, version1, total words (9..512), kind (none0, explicit1,
colon2, braces3), indentation width1..8, fold0/1, count0..128,
conditional terminator length0..64 followed by ASCII words.
Records: flag mask (open bit0, close bit1, middle bit2), identifier
length1..64, characters. Merge overlapping words (OR flags).
Native INDENT_PLAN consumes full immutable source and exact
committed lexical class prefix for the caret (count == caret);
validates input/rules. Treats string and comment chars as spaces
but preserves LF. Prior rows derive depth or last nonblank raw
leading spaces. Explicit BASIC handles open/close/middle and exact
conditional terminator; braces use row delta and leading closes;
colon Python uses configured opener + terminal colon and middle
dedent; plain/Hack keep leading spaces. At midline preserve raw
leading spaces according to existing editor contract; target/next
clamp 0..256. No document edits, typed KEY events or renderer yet.
Returns six fields: current start/end, atEnd, oldIndent,target,next.
Table6656..7167; 6560 source len,6561 caret,6562 table words,
6563 return,6564 status,6565..6570 committed plan,6571..6655 scratch.
All committed fields preserved on error. Exact THEN token boundary
and configurable fold also fixed in host preview lexer helper.

## ASE1 native filename detection

Tools/atlas_extension_setup.py emits manifest of all five profiles:
plain0, BASIC1, Python2, C3, Jack4, Hack5. Header AS E1, version1,
total words6..1024, count0..80, reserved0. Record profile1..5,
suffix length1..12 (without dot), ASCII lowercase alphanumeric.
Native EXTENSION_DETECT accepts 1..64 printable filename chars,
selects exact last-dot suffix case-insensitively; bare/trailing dot,
unknown suffix -> plain0. Dotfile names follow JS detector. Validates
all records including after a match, rejects multiple matching
records as ambiguous and malformed data without publishing result.
Table4096..5119, filename6144..6207, controls as WORD_CLASS.
No file I/O or native setup publication yet.

### Evidence

- Native document lex actual CPU RTL 69 cases, 3,521,606 retires,
  740,615 guarded reads / 340,431 writes, 70,656 full committed
  class and rollback checks; 1,670 ROM words incl word classifier
  and trampoline. Independent existing JavaScript lexer across
  all five languages, plain and edited setup, max document and
  unterminated quotes/comments, malformed rules and word tables.
- Native indent actual CPU RTL 98 cases, 1,189,915 retires,
  234,686 reads / 88,617 writes, 5,046 plan/class checks; 1,388 words.
- Actual chained lexer + indentation CPU RTL 82 valid cases,
  8,974,248 retires, 1,822,800 reads / 853,071 writes, 4,933
  plan/class checks; 3,066 words incl trampoline. Actual native
  prefix classification feeds native plan, not expected classes.
- Native ASE1 filename detector actual CPU RTL 59 cases,74,918
  retires,15,577 reads/6,832 writes;285 ROM words incl trampoline.
  Extension customization and malformed/conflicting table, exact
  JS detection. Host lexer/indent regression PASS.

All scratch is test-only and overlaps current normal OS workspace.
Current union has 689 ROM words free; these isolated routines need
additional compaction or a deliberately approved software/runtime
placement, not silent removal of shared GUI or BASIC. Next protected
verified profile bundle/load and publication, immutable source/lex
snapshot, native document file identity and editor event/render
integration. No physical SD/MMIO or board acceptance.

## ASP1 protected setup publication and staging

The **editable source** remains Software/apps/atlas_edit_languages.json.
Tools/atlas_editor_setup_pack.py compiles it into EDITOR.ASE and six
data-only binary files (PLAIN.ASP, BASIC.ASP, PYTHON.ASP, C.ASP,
JACK.ASP, HACK.ASP); no executable bytes or host filesystem paths.
Run from the root:

    python Tools/atlas_editor_setup_pack.py Software/apps/atlas_edit_languages.json out-editor-setup

Output directory must not yet exist. Binary files are little-endian
16-bit words. ASP1 header is ten words:

| Word | Meaning |
| --- | --- |
| 0,1 | 0x5341, 0x3150 (ASP1) |
| 2 | version 1 |
| 3 | exact profile ID, 0..5 |
| 4 | total words, 10..1792 |
| 5 | ASW1 word count |
| 6 | ASL1 word count, exactly 100 |
| 7 | ASI1 word count |
| 8 | ASC1 word count, exactly 20 |
| 9 | reserved, zero |

The four contiguous sections follow in that order. The loader
accepts only a trusted staged file (marker RAM20=2, verified AtlasFS
status RAM44=12, exact even byte length RAM131). It validates header,
bounds and every section with the actual native validators before
selecting the inactive bank. Candidate external banks 215 and 216
are **test-only**, disjoint from ATX3 banks 208..214; no physical map
allocation. Each word is written to the inactive bank then compared
against the original snapshot with bank write protection enabled.
The original bank selector must be restored and read back before
publication; active metadata is never rewritten on a failed load.
Generation is nonzero and cannot wrap. A failed selector restoration
sets sticky quarantine; no further bank accesses until trusted reset.

ABI: RAM3110 active A/B selector (0 none, 1 A, 2 B), RAM3111..3113
and 3114..3116 are generation/profile/length for A and B; 3117 exact
requested profile, 3118 trusted return PC, 3119 status (1 valid, 2
rejected, 3 quarantined), 3120 sticky quarantine. Scratch 3121..3190.
SETUP_LOAD overwrites exclusive local snapshot 8192..9983 and may
overwrite former lexical workspace; it **always clears** stageReady
RAM3140, including on failure. No caller may reuse classes/plan after
load without a fresh stage and document analysis.

SETUP_STAGE snapshots the active protected bank, restores the old
selector before validation, validates all sections again and exposes
local immutable ASW1 (4096 onward), ASL1 (6400..6499), ASI1
(6656 onward) and ASC1 (6248..6267). Existing source, committed
classes and published plan survive stage success and failure.
Only status 1 plus stageReady=1 authorizes use of the staged data;
RAM3141..3145 expose generation/profile/word/rule/indent counts.
The trusted editor must explicitly invalidate/re-stage when changing
file identity or profile. This is a serial, exclusive isolated
service: not yet called by the resident editor or actual AtlasFS.

The isolated test fixtures execute the load, stage, native document
lexer and native indentation plan on the same real Hack CPU RTL
against a synthetic two-bank window. The fixture injects bad
section data, selection/write/readback failures and restoration
failure, and compares actual staged config, lexical classes and plan
against the independently maintained JS editor. It must not be used
to diagnose or modify a physical device.

### M7-EDIT-SETUP2 compact common validation

SETUP_LOAD and SETUP_STAGE share exact header validation (raw header
4096, expected length 3124), one section staging and validation path
(raw snapshot base 3137, trusted continuation 3139, result flag 3133).
The isolated bank/load protections and publication rules are unchanged.
Both validate the ASC1 theme at the final table location 6248..6267;
the standalone THEME_VALIDATE routine remains available independently.
Later sections copy first; forward ASW1 copy cannot overwrite an
unread section. Empty document validation saves/restores prior
count and plan even when a section is rejected. Loader still
invalidates stage readiness and owns its exclusive raw snapshot.
Operator literals are compared as seven exact sorted ASCII ranges,
not a changed language rule. Combined isolated fixture 3,888 ROM
words (previous 4,271); actual CPU RTL loader 38 cases and stage/
lexer/indent six-profile chain repeated successfully. No resident
editor integration or physical memory allocation yet.

## M7-EDIT-RESIDENT1 experimental combined placement and SETUP

The new opt-in build flag `--native-editor-services` requires the
complete native BASIC/GUI profile. It links all six native services
without replacing any existing resident widget or language. Current
reference build is 32,657 words, 111 free. The separately packaged
SDK0.5.1 still uses the 28,282-word standard image without this
experimental option. No physical bank allocation or board release.

`Tools/atlas_editor_resident.py` relocates the audited isolated ASM
address literals, with a specific exception for the original shared
6500 ASL-boundary/quote-scratch literal. The resident limit is 1,024
ASP1 words (2,048 bytes) and 1,024 ASW1 words; the isolated packer's
larger 1,792-word format remains valid only for the isolated profile.
All six current default bundles are within the resident limit. Files
above the resident limit fail before bank selection.

| Local words | Resident editor ownership |
| --- | --- |
| 256..1279 | immutable source and exclusive load raw snapshot |
| 1280..2303 | working classes |
| 4096..5119 | ASP1/ASE1 verified-file staging, ASW1 |
| 5120..6143 | committed classes |
| 6144..6243 | ASL1 |
| 6244..6755 | ASI1 |
| 6756..6775 | ASC1 |
| 6776..6839 | word / filename token |
| 6840..6866 | word/extension controls and scratch |
| 9668..9748 | persistent setup metadata and loader scratch |
| 9749..9904 | lexer/indent controls and scratch |

Persistent profile metadata is outside BASIC's 256..4095
exclusive workspace. Closed-app source/working classes can be reused
only during serialized analysis; the validated code/active state
banks, directory cache 6912..9215, font metadata 3000/3001/3034/3035
and console shadow 10000..13603 are untouched. Filesystem staging
and DESKTOP invalidate stageReady (9698); any future caller must
re-stage before relying on data. Active setup banks 215/216 continue
to be candidate synthetic ownership only.

The optional shell `SETUP BASIC.ASP` uses existing checked AtlasFS
lookup and sector read, checks minimum header length, and derives
the exact profile ID from the validated native bundle header.
SETUP LOADED (76), SETUP ERROR (77), SETUP NAME (usage 11);
checksum failure remains the existing READ ERROR (13), unknown
bank restoration uses the existing shell quarantine. No partial
publication, arbitrary bank ID, device write or source execution.
ASE1 extension selection, stage, lex and indent services are resident
and separately tested, but the shell does not yet invoke these
for an actual AtlasEdit document. Syntax colors, automatic indent
mutation, file saving and renderer binding remain open.

Actual complete-ROM CPU RTL used a fixture reset trampoline to call
all six profile service chains; 20 stage attempts, 994,901 retires,
261,888 guarded reads,132,803 guarded writes,91,728 checks,6,686
external reads /2,449 writes. Host actual instruction model: 927,149
steps,47,760 protected RAM comparisons. The functional guest runtime
also exercised MOUNT, SETUP valid BASIC and Python bundles, corrupt
header rollback, bad sector checksum rejection, DIR and unchanged
read-only disk: 4,876,407 cycles. These are isolated CPU/synthetic
bank and functional core results, not full top or physical acceptance.

## Resident UI binding (experimental COLOR1/ENTER1)
The optional resident editor candidate links with BASIC and GUI in
32,676 words. Verified SETUP remains the profile selection entry.
Only the normalized verified EDIT.ATX file gets syntax/indent
services; another name with identical bytes does not. No committed
profile or invalid view extent gives plain color fallback. The
protected frame bank is restored; uncertain restore aborts rendering.
TEXT uses configured palette indices, GUI uses configured view ink
only. Labels, buttons and caret retain their original rendering.
The document source extent is at most 1,024 words.

During a trusted Enter event, the resident lexer classifies the
prefix ending at the caret and prepares the indentation plan. The
experimental app syscall SYS40 consumes one selector (0..6) and
returns one field (ready/status, leading start, leading end, at end,
old indent, target indent, next indent). Invalid selector rejects
the call; outside the authorized current Enter plan returns zero.
The plan readiness is cleared per key and after event. Default
ATX3 decoders do not admit this extension. EDIT.ATX smart build
applies a single capacity-checked suffix shift, indentation and
newline; if the full operation cannot fit it falls back to ordinary
newline without partial indentation mutation.

Native filename extension lookup, actual file open/save and full
hardware qualification remain separate milestones. The current
document is unsaved; no SD writes are performed.

## Native NEW command (experimental NEW1)
NEW takes a canonical AtlasFS filename of 1..16 ASCII characters,
normalizes it through the same shell name checker and selects its
last extension using the verified EDITOR.ASE resource. Unknown or
missing extension selects profile 0 (plain). The result selects
L0.ASP through L5.ASP, whose declared profile ID must match the
manifest. Both resources are read and validated through the
existing AtlasFS transport; a truncated manifest, missing profile
or matching file checksum with wrong profile ID fails before app
launch. A successful setup then resolves and loads EDIT.ATX.
These extra numeric aliases are produced by atlas_editor_setup_pack
with --resident and allow manual named SETUP resources to remain
available.

NEW creates an empty unsaved buffer; it does not open the filename
from disk or associate it with a persistent save target yet. No
writes to the image, no new file, no replacement of existing data.
The selected profile remains active after the app closes.

## PC source export (SDK0.7)
The browser-side export adapter is not a guest filesystem device.
Only an explicit click on Quelltext exportieren creates a PC text
download. It requires a stopped-in-ready editor event with no pending
keyboard/graphics/text operation and exact bundled EDIT.ATX code
words in the verified loader segments. Reads only published paired
state bank 208/209 and frame bank 210/211; validates record/payload
extents, single view, ASCII/LF, length/caret and exact agreement of
the document bytes in both banks. No memory writes or device calls.
The active setup profile determines the suggested atlas-edit suffix;
original NEW basename is not retained. Existing guest files remain
read-only and OPEN/SAVE are not implemented. The user can pack the
downloaded source into a fresh image for native BASIC or compile it
with the PC SDK to ATX3.

## Read-only OPEN (experimental OPEN1, not SDK0.7)
OPEN NAME first resolves and reads the requested file through verified
AtlasFS (before committing any new language profile). Max 1024 input
bytes; ASCII printable and LF, CRLF normalized to LF, isolated CR,
tab, other control bytes rejected. Empty file valid. Unpack uses
nonoverlapping 9921..9925, then normalize in RAM256..1279.
Reserve bank217 exclusively in the experimental memory map, write
with checked bank select and readback each word; restore selector
before setting ready. 9917 ready, 9918 saved selector, 9919 length,
9920 sum of normalized words. Next load extension manifest and matching
profile, then verified EDIT.ATX. Any abandoned OPEN invalidates ready.
Optional seeded editor bytecode invokes SYS41 at START only; the
native service requires editor identity, validated length and memory
capacity, reads bank217 write-protected once into local app data,
checks sum and restores inactive frame bank before continuing.
Older editor without SYS41 aborts rather than show blank. No existing
document is written; editing loaded text changes the unsaved copy.
Tested functional and actual CPU RTL with synthetic banks. No native
writeback, no physical board validation. The next SDK must pair this
ROM with seeded EDIT.ATX and update the host exact-code export check.

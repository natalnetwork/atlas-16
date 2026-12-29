# Atlas OS — cold bootstrap (M5a, ABI draft 1)

This code runs on the **guest Hack CPU**, not on the ARM HPS. It is the
first kernel scaffold, not yet a shell, filesystem, GUI, scheduler or a
complete Nand2Tetris OS. Classic fallback deliberately uses only the
original SCREEN and RAM after probing a disabled MMIO register. The
identical ROM can be installed in either hardware mode.

## Reproduce

From repository root, using Python 3 and the existing Hack assembler:

    python3 Tools/build_atlas_os_boot.py build/atlas-os

Outputs: readable assembly, standard ASCII binary `atlas_boot.hack`,
16-bit hex for simulators, and the expected 8192-word screen image.
The assembler rejects implicit RAM variables to prevent ABI collisions.

The integration regression is:

    python3 Tools/test_atlas_os_boot.py

Use Icarus Verilog 12 or later and its matching vvp. The testbench loads
the real generated ROM through the HPS mailbox while the core is held;
the HPS-DDR native 256-bit line model is synthetic, not a physical board.

## Draft memory ABI (word addresses, 16-bit words)

| Address / region | Meaning |
| --- | --- |
| 0..4 | SP, LCL, ARG, THIS, THAT; SP starts at 256 |
| 5..10 | Scratch / unspecified after boot |
| 11..15 | Bootstrap scratch; zero after success |
| 16 | Boot state: 0 initializing, 0x1601 Hack+ ready, 0x1602 Classic fallback ready, 0x16FF bootstrap failure |
| 17 | ABI version = 1 |
| 18 | Storage armed snapshot, 0/1; no sectors accessed |
| 19 | Reserved, zero at successful completion |
| 20..255 | Kernel workspace, cleared on cold start |
| 256..4095 | Downstream stack reservation, contents unspecified |
| 4096..16383 | Downstream application/heap reservation, contents untouched |
| 0x4000..0x5FFF | Classic monochrome screen, 512×256 |
| external 0..8191 | Hack+ monochrome screen, 512×256; accessed through banks 0/1 |
| bank register | 0 and not write-protected when boot completes |

IRQ global enable and mask stay zero; pending bits are acknowledged once
during initialization. New asynchronous events may become pending while
masked. No vectors, ISR ABI, or interrupt-driven kernel services are
installed yet. The initial storage observation is **not** a mounted
filesystem or evidence of usable media.

The bootstrap clears only its workspace and selected framebuffer; it
draws an original monochrome ATLAS16 banner. Each cleared or drawn word
is read back, with a failure latch on mismatch. This is a startup
sanity check, not a complete physical RAM diagnostic: transport errors
returning zero may be indistinguishable from expected zero data, and
the OS writes only the first 16 KiB of external memory. True physical
DDR ownership and full-window verification remain host-side gates.

**Cold boot only** (board resets scanout to monochrome, base 0 and
default palette). Loading this ROM into a running guest with changed
scanout mode is not covered. The physical board requires the reviewed
HPS/DDR boot guard and verified memory reservation before release of
the CPU. Do not treat successful simulation as permission to write
physical HPS DDR.

## Verification checkpoint

M5a (2026-12-26): `python3 Tools/test_atlas_os_boot.py` exited 0 with
**75,209 checks** on Icarus Verilog 12.0. The identical 1,485-ROM-word
program loaded and booted in Classic (203,732 simulated system cycles)
and Hack+ (393,974 cycles with synthetic guarded DDR), using the 25 MHz
falling-edge video phase. Every one of the 8,192 active and inactive
framebuffer words was inspected in both modes, as were ABI markers,
workspace, segment pointers, untouched application sentinel words,
IRQ state, and bank restoration. A dropped native write at address 0
produced 0x16FF rather than ready (4,497 cycles). These cycle counts
measure the simulation fixture, not physical boot time.

## Optional M5b guest HAL services profile (draft)

Build with:

    python3 Tools/build_atlas_os_boot.py --services build/atlas-kernel
    python3 Tools/test_atlas_os_boot.py --services

Without the flag, the original M5a ROM remains unchanged. The services
image starts the cooperative poll loop only after the successful
bootstrap; failure still enters the safe idle loop.

| Word | Meaning (services image only) |
| --- | --- |
| 20 | HAL state: 0 not initialized, 1 Classic keyboard only, 2 Hack+ timer and keyboard |
| 21, 22 | Low/high 16-bit words of the 32-bit serviced timer-event counter |
| 23 | Current sampled keyboard word; 0 means no key |
| 24 | Changed nonzero keyboard samples, modulo 65536 |
| 25 | Last nonzero keyboard sample |
| 26 | Private foreground polling scratch |

The timer ISR is non-nested, uses IRQ source 2 only, and writes its
vector before enabling. It increments the low word and carries to the
high word; its only ordinary RAM writes are to words 21 and 22. It
acknowledges the timer status and controller and returns using the
hardware context-restore command. A reader can snapshot the 32-bit
counter with high/low/high reads and retry on changed high word. All
other IRQ sources stay masked. With a 50 MHz system clock and reload
49,999, subsequent expiries are one millisecond apart; the initial
expiry occurs after the hardware's reset count of 65,535 clocks.
These are **serviced events**, not a timekeeping guarantee under
arbitrary IRQ masking or prolonged service; sticky events can coalesce.
No preemptive scheduler or general ISR dispatch framework yet.

The keyboard register exposes the current held key, not a queued
stream. A held key produces no repeats; a release followed by the
same key, or direct replacement by another nonzero key, increments
the count. Samples may be missed if the foreground is not polling;
this does not replace a buffered input API, full keyboard mapping,
or the eventual CLI.

Classic has no timer/IRQ support and never enables the extended
hardware. Both modes use the same keyboard polling code.

M5b verification: the original bootstrap with the new service assertions
failed at "guest services initialized" (RED, exit 1). With the optional
1,563-word service ROM, the actual HPS-loaded CPU and timer passed
75,523 checks (GREEN, exit 0), including Classic isolation, held-key
suppression, release/repress, direct replacement, actual timer interrupt
entry and return twice, 16-bit-to-32-bit carry, continued foreground
input, and failure preventing initialization. The carry test starts
from a bench-seeded low word of 0xFFFF; it does not pretend to have
waited 65,536 interrupts. No physical keyboard, timer or DDR was tested.

Default ROM remained byte-identical; the expanded default regression also passed 75,210 checks.

## Optional M5c nonblocking, read-only sector HAL

    python3 Tools/build_atlas_os_boot.py --storage build/atlas-storage
    python3 Tools/test_atlas_os_boot.py --storage

The flag implies services. Without it, default and services ROMs retain
their previous binary contents. This is a guest I/O primitive, not a
filesystem and not a raw HPS disk driver. Only the already defined
single-sector READ transport is used. Linux/HPS still owns the
authorized disk-image file service and must arm a fresh session after
CPU release. The guest examines armed status per request, not the
cold-boot snapshot at RAM18.

| Word | Meaning (storage image only) |
| --- | --- |
| 27 | Caller posts 1 to request READ; HAL clears it when consumed |
| 28/29 | 32-bit LBA low/high, written before posting |
| 30 | Timeout in serviced timer ticks, 0 defaults to 1000, 1..32767 accepted |
| 31 | 0 idle, 1 in progress, 2 complete/valid, 3 unsupported/unarmed, 4 transport not idle, 5 device error, 6 timeout, 7 protocol error, 8 invalid command/timeout |
| 32 | Raw 16-bit device error (host code in high byte); zero if not submitted |
| 33..41 | Private sector state, index, timing, pointer and independent finite poll budget |
| 42 | Count of overlapping commands explicitly dropped, modulo 65536 |
| 3840..4095 | Reserved 512-byte sector buffer, 256 words, little endian within each word |

For this profile alone, the stack allocation is 256..3839; the sector
buffer is not initialized at startup. The caller must exclusively own
the mailbox, not modify private variables, post only after the previous
request completes, and treat buffer contents as valid **only** when
RAM27=0 and RAM31=2. A new request logically invalidates the previous
buffer; errors/timeouts do not promise to erase stale or partial words.
Do not use the buffer as general application memory.

Classic and an unarmed HPS transport return unavailable without any
storage register writes. A non-idle armed transport is rejected without
claiming or cancelling unknown ownership. A submitted READ snapshots the
LBA via the MMIO shadow registers, waits for terminal state cooperatively,
then explicitly selects each of the 256 indexes and waits for read-valid.
Data is copied one word at a time; the final success marker is published
only after the transport is ACKed. The poll loop continues keyboard and
timer services between steps. Any owned timeout cancels busy READ work,
captures device error before ACK, and publishes invalid status; no
automatic retry. Host tokens prevent stale completion from publishing
data. There is also a finite independent poll-step watchdog to avoid
an infinite wait if the timer stops. The timeout uses serviced ticks,
not guaranteed real wall-clock milliseconds. No media-write, PREP,
WRITE or CPU DATA-write operation is implemented here.

Filesystem mounting, allocation, directory formats, writes, application
ABI, and live HPS disk-image service remain separate gates.

M5c verification (2026-12-26): RED old service ROM failed to consume the
sector request (exit 1). GREEN `--storage` 1,833 words and **76,518 RTL
checks**, exit 0. Real CPU/MMIO and synthetic HPS host cover unavailable
without MMIO writes, delayed session arm, exact 32-bit LBA and tokens,
overlapping command dropped with original LBA intact, full 256-word
data copies twice including after cancellation, buffer sentinels,
keyboard while claimed, timer IRQ progress, host error, incomplete
transfer, claimed and unclaimed timeout, stale completion and invalid
request rejection. No PREP/WRITE/DATA-write observed. The default and
services images remain byte-identical to M5b and both re-ran cleanly
(75,210 and 75,523 checks). No Linux media driver or actual DDR/SD used.

## Optional M6b1 AtlasFS header probe

    python3 Tools/build_atlas_os_boot.py --filesystem build/atlas-fs-guest
    python3 Tools/test_atlas_os_boot.py --filesystem

This profile implies the read-only storage HAL. It probes the native
AtlasFS v1 superblock through the *actual* sector HAL, not via a second
private disk interface. It does **not** mount the directory yet.

| Word | Meaning (filesystem profile only) |
| --- | --- |
| 43 | Command: 1 probe volume header; other nonzero values invalid |
| 44 | 0 idle, 1 probe active, 2 validated **header only**, 3 unsupported/I/O error, 4 malformed header, 5 invalid command, 6 sector busy |
| 45 | Validated total sector count |
| 46 | Validated directory sector count |
| 47 | Validated active entry count |
| 48 | Validated data start LBA |
| 49 | Expected directory checksum (not yet verified) |
| 50..53 | Private header-validation scratch |

The caller must serialize filesystem commands with direct sector users;
the filesystem refuses a new probe while a direct sector read is active.
It posts LBA zero to M5c, polls completion without bypassing the timer
or keyboard, and validates exact magic/version/flags, signed-safe
volume and directory bounds, canonical directory shape, all 256 checksum
words and all 245 reserved words before marking the header valid.
The metadata is cleared on new commands and remains untrusted unless
RAM43=0 and RAM44=2. A failed probe never supplies a valid filesystem
header. The directory checksum, filenames, extents and file contents
remain unverified. No mount, execution, write or real media access is
claimed.

M6b1 verification: prior ROM RED failed "filesystem request consumed"
(exit 1). GREEN `--filesystem`, 2,071-ROM-word profile, **78,090 RTL
checks**, exit 0. Real CPU, real sector transport, synthetic DDR/HPS
host; exact headers from the reference packer: ordinary, empty,
256-entry/16-directory-sector boundary; re-signed invalid magic,
version, flags, high-bit total/entry count, directory geometry,
data start, nonzero reserved word, plus invalid checksum.
Metadata is unpublished on every error, Classic makes no storage
writes, busy direct-sector ownership preserved, host error retained,
keyboard and timer continue. The three prior ROMs are byte-identical.
Header success is not a mounted directory; see
`Doc/ATLAS_FS_MOUNT_PLAN.md` for downstream gates.

## Optional M6b2 AtlasFS full directory gate

    python3 Tools/build_atlas_os_boot.py --directory build/atlas-fs-dir
    python3 Tools/test_atlas_os_boot.py --directory
    python3 Tools/test_atlasfs_guest_parser.py

This implies the filesystem/storage/services profiles. After command
1 has produced status 2 (header valid), command 2 validates the
**whole directory**. New command/status semantics for this profile:
RAM43=2 requests directory validation, RAM44=7 means directory busy,
RAM44=8 means every directory entry and directory checksum are valid.
Command 2 without a valid header is rejected (status 5). A new header
probe invalidates prior directory status; failures clear header
metadata. Status 8 does not verify the actual contents or backing
length of file extents and does not authorize file execution.
RAM54..90 are reserved private directory validation scratch; prior
stack and sector buffer locations remain unchanged.

The native guest reads only the declared directory LBAs 1..N through
the cooperative sector HAL, validating one sector at a time. It
accumulates modulo-65536 checksum; checks exact active/unused entry
markers, reserved fields, packed canonical ASCII name bytes and
zero padding; compares names low-byte-first across sectors; computes
ceil(unsigned 32-bit file byte length / 512) using only Hack arithmetic;
rejects signed overflow, noncanonical empty files, holes, overlap,
and out-of-range extents *before* adding count to the cursor. Final
directory checksum, remaining entry count and final data cursor
must all match the previously validated header. No data extent is read
by this phase, and no disk write path exists.

The caller remains responsible for serialized sector/filesystem
requests; an overlapping filesystem command during a header/directory
request is discarded rather than interrupting the owned read. Keyboard
polling continues between sector parses; the timer ISR is enabled
throughout. Without `--directory`, all earlier ROM profiles should
remain byte-identical.

M6b2 verification: original header-only ROM RED rejected directory
command (exit 1). GREEN final 2,652-word directory ROM,
**84,174 actual full-top RTL checks**, exit 0. 18 directory fixtures from
the canonical packer (empty, 32-bit file lengths, cross-sector ordering,
maximum 256 entries / 16 sectors) plus re-signed malformed markers,
packed characters/padding, duplicate/cross-sector unsorted names,
overlap, size/count/overflow, empty extent, trailing slot, final cursor,
checksum and host error. All outcomes matched; no data LBA or write
commands, competing filesystem commands could not abandon in-flight
header/directory reads. Independent Hack oracle **168 fixtures**
including deterministic randomized metadata corruptions against host
validator and maximum volume; dense 16-long-name sector executed
35,146 oracle instructions, not a physical timing guarantee. All four
earlier ROMs byte-identical; host codec regression 10 groups PASS.
No physical HPS/SD or file contents validated.

## Optional M6b3a verified AtlasFS name lookup

    python3 Tools/build_atlas_os_boot.py --lookup build/atlas-fs-lookup
    python3 Tools/test_atlas_os_boot.py --lookup
    python3 Tools/test_atlasfs_lookup_oracle.py

This implies directory validation. After status 8 (directory valid), or
a completed prior lookup (9/10), the caller writes RAM93=1..16 name
length, RAM94..101 eight little-endian name words padded with zero, and
posts RAM43=3. The guest snapshots the full query before issuing I/O.
Malformed length is rejected with status 5; a malformed/padded or
noncanonical name cannot match any canonical entry. Lookup repeats
the entire directory validation through M5c, checking all entries,
extents and checksum against the verified header, even after finding
a candidate. No file data sector is read.

RAM44=7 during the scan, 9 matched, 10 no match; existing error
statuses apply. Only when RAM43=0 and RAM44=9 may the caller consume:

| Word | Validated matched-entry metadata |
| --- | --- |
| 110 | First LBA (0 for empty file) |
| 111 | Sector count |
| 112 / 113 | Byte length low / high words |
| 114 | Expected allocated file word checksum (not yet verified) |

RAM92, 102..108, 115..123 private lookup state, candidate and frozen
query; public metadata is cleared on new requests/error/miss.
Lookup status 9 proves a valid entry only, not file data integrity or
executable validity. Status 10 preserves the verified directory.
Caller must serialize filesystem and direct-sector users as before.

M6b3a verification: earlier directory-only ROM RED yielded status 8
instead of lookup status 9. GREEN 2,870-word ROM, **79,539 actual
full-top RTL checks**, exit 0. Real CPU/MMIO with synthetic HPS/DDR:
two-sector directory scan, first/last and empty entries, 32-bit file
size metadata, frozen query despite caller mutation during claimed
read, missing/lowercase names and later-directory corruption after an
early candidate. No candidate exposed before final scan; no data LBAs
or media writes. Independent Hack oracle 34 fixtures PASSED incl
invalid query lengths and dispatch/snapshot. Directory profile
machine code unchanged; 168 directory oracle regressions PASS.
The actual RTL test used an isolated exact source copy with the same
production RTL, verified its ROM and all changed test/source files
byte-identical to this repository. No actual board or volume mount.

## Optional M6b3b bounded validated file reader

    python3 Tools/build_atlas_os_boot.py --file-read build/atlas-fs-files
    python3 Tools/test_atlas_os_boot.py --file-read
    python3 Tools/test_atlasfs_file_oracle.py

This implies verified lookup. Command RAM43=4 requires status 9
(successful, fully revalidated name lookup). The reader rechecks
size/count and retained extent bounds, then reads each file LBA
through the M5c sector HAL. RAM44=11 active, 12 complete contents
verified, 13 too large; existing error statuses apply. The only
valid data result is RAM43=0 and RAM44=12, with exact byte length
RAM131. A new request invalidates that length. Commands posted while
an owned read is active are discarded, not used to abandon it.

For this profile **only**, reserve internal RAM4096..6143 (2,048 words,
4 KiB) as file staging; application memory begins at 6144. The
previous stack and one-sector buffer remain unchanged. RAM124,
132..141 are private read state. File size >4096 receives status 13
without any file READ. Empty files are verified without a data-sector
request and publish byte length zero. The caller must not treat bytes
past the exact length (or any staging word when status is not 12) as
valid; stale/partially copied words need not be erased.

The reader checks all allocated words' modulo-65536 checksum, exact
EOF, zero whole-word padding and the high-byte pad of an odd final
word. No verified marker/length is published on early/failed/checksum-
mismatched reads. An actual payload corrupted after a successful
lookup is detected at the final content check (checksum is accidental
corruption detection, not authenticity). It never writes to media,
never reads outside the retained extent and never executes image bytes.
Lookup can be repeated after status 12 or 13. A failed read preserves
the raw sector error (when present) and invalidates filesystem
metadata; the caller must reprobe before another read. Larger files
and writable filesystem support remain separate gates.

### Filesystem dispatcher timing correction

The file-read full-CPU test exposed an asynchronous mailbox race
between rejecting a too-large file and posting the next lookup.
Earlier directory/lookup dispatchers sampled RAM43 multiple times:
a command posted after an initial zero read could reach the
header-only fallback and be rejected as an invalid command. The new
dispatcher checks active states first, then samples the command once.
No command means immediate return; a nonzero command is retained in
private RAM91 and routed without rereading. A command posted afterwards
is processed on the next complete dispatch. This correction intentionally
changes the directory and lookup profile ROMs as well as file-read;
the four pre-directory ROMs remain byte-identical. The independent
oracle inserts a late command precisely after the empty mailbox read
in each affected profile and requires the next pass to handle it.

M6b3b verification: prior lookup-only ROM RED rejected file command 4.
First full RTL run then reproduced dispatcher race at the lookup
following a too-large file; a focused real CPU fixture reproduced it.
The single-sample correction and 3 precisely interleaved command
oracle regressions resolved it. Final GREEN **83,753 actual full-top
RTL checks**, 3,128-word ROM, exit 0. Valid 3-byte odd file, 513-byte
multi-sector file, empty file without READ, 4,096-byte exact maximum,
4,097-byte refusal without READ, corrupt EOF high-byte/payload
checksums, failed second host sector, staging boundary sentinel,
raw error and prior result invalidation all tested. **41 independent
file-read/atomic dispatch oracle cases** passed. Four pre-directory
ROMs remain identical; 168 directory and 34 lookup parser oracle
regressions passed. Physical HPS/SD and executable validation are
not claimed.

## Optional M6c1 native guest monochrome console

    python3 Tools/build_atlas_os_boot.py --console build/atlas-terminal
    python3 Tools/test_atlas_os_boot.py --console
    python3 Tools/test_atlas_console_oracle.py

The profile implies the validated file reader. A guest-native original
5×7 ASCII font (Tools/atlas_console_font.py, 96 glyphs incl. replacement)
is initialized in RAM6144..6911, eight scanline words per glyph. This
profile alone reserves that region; application RAM starts at 6912.
No external font or host-rendered overlay. The terminal is 32 columns
× 28 rows, one 16-bit screen word per cell scanline, below the y<32 boot
banner. Glyph bits occupy the leftmost five pixels of each cell.
Classic uses SCREEN; Hack+ uses bank 0/1 monochrome framebuffer.
The kernel restores bank 0 after rendering, doesn't modify video mode,
and leaves the inactive framebuffer untouched.

RAM142 ready=2 after font/prompt "ATLAS> " initialized; RAM143 column
0..31, RAM144 row 0..27. RAM145 holds a 16-bit character; caller posts
RAM146=1, result RAM147 0 initial,1 busy,2 complete,3 invalid command
or cursor. Caller must write character before request, serialize
commands and wait for result. Private render scratch RAM148..154.
Supports CR(13), LF(10), backspace(8) erasing the preceding cell
without crossing line boundary, printable ASCII 32..126 and explicit
replacement glyph 127 for other codes. Auto-wrap to next row; bottom
wrap/newline clears only the terminal area and resets cursor (not
yet scrolling). This intentionally bounded clear is synchronous;
the IRQ timer remains enabled but keyboard polling resumes when the
render returns. The new request is sampled once, so a late post after
a zero read waits for the next scheduler pass.

M6c1 RED old ROM did not initialize console. GREEN **133,389 actual
full-top RTL checks**, 6,201-word ROM, exit 0. Both modes: exact
font initialization, prompt pixel words, distinct lowercase, erase,
CR/LF, replacement, cursor and bank-boundary wrap, invalid cursor,
whole text-area clear, preserved banner, inactive frame and adjacent
application memory sentinel; keyboard and timer/sector service tests
also passed. Independent Hack oracle **208 fixtures** validates every
glyph, both screen mappings, controls, random cells, bounds, late
mailbox post and clear. Clear measured ~64.9k oracle instructions,
not physical timing. Seven prior ROM profiles byte-identical.
No actual FPGA/HDMI evidence or shell/keyboard CLI yet.

## Optional M6c2 native keyboard command shell

    python3 Tools/build_atlas_os_boot.py --shell build/atlas-shell
    python3 Tools/test_atlas_os_boot.py --shell
    python3 Tools/test_atlas_shell_oracle.py

Implies native console. HELP and VERSION are actual guest built-ins
(case-insensitive); unknown commands produce a bounded diagnostic and
a new prompt. The case-preserving input is echoed to the active
framebuffer, not a Linux shell. HPS current-key samples are consumed
using RAM24/25; Enter/BS support existing HPS 128/129 as well as ASCII
10/13/8. Held key does not repeat; response rendering may drop new key
samples (the existing HAL is not an event FIFO). Unsupported special
keys are ignored. A fixed 24-character line fits the 7-cell prompt;
extra printable input is not echoed and sets a sticky overflow
marker, so Enter rejects *all* of the truncated line instead of
executing it. Backspace cannot erase prompt cells.

RAM155 shell stage 0 init/1 input/2 response, 156 last consumed key
count,157 input length,158 overflow,159 output index; 160..183 line
buffer; 185 scratch;187 completed-response counter,188 diagnostic
outcome (1 help,2 version,3 unknown,4 overflow,5 empty);
192..223 response queue. Shell owns the existing console mailbox in
this profile, posts one character per scheduler pass and waits for
the renderer to finish. New key samples during response are discarded
on return to input stage. No filesystem operations from these basic
built-ins.

Verification: RED prior console lacked native shell ready state (exit1).
First RTL run exposed an observation race: test saw the consumed-key
counter before corresponding echo had even posted. The fixture now
waits until the actual renderer retires before checking glyphs.
GREEN **82,346 full-top RTL checks**, 6,960-word ROM, exit 0 in Classic
and Hack+; actual HPS keyboard mailbox, mixed-case HELP, VERSION,
hold/release/repress, HPS and ASCII backspace/Enter, unknown command,
25-byte overflow and repeated prompt, timer and zero storage writes.
Independent Hack oracle 18 scenarios (both modes) incl keys during
response, special key ignored and overflow followed by backspace.
Prior console ROM byte-identical. No physical keyboard or board tested.

## Optional M6c3a native MOUNT and TYPE commands

    python3 Tools/build_atlas_os_boot.py --shell-fs build/atlas-shell-fs
    python3 Tools/test_atlas_os_boot.py --shell-fs
    python3 Tools/test_atlas_shell_fs_oracle.py

Adds case-insensitive MOUNT and TYPE NAME, with filename arguments
normalized from ASCII lowercase to canonical uppercase. 1..16
characters, first alphanumeric, remainder alphanumeric/period/
underscore/hyphen; no spaces or path separators. The shell uses the
existing guest filesystem mailbox: MOUNT performs header probe then
whole directory verification, status and text reflect the result.
TYPE requires a successful mount, performs fully revalidated lookup
and the bounded 4 KiB complete file reader, and streams a file only
after status12 (verified data). Printable bytes retain case, LF/CR
retain line control, other bytes show the explicit replacement glyph;
no ANSI/control execution, no launching or media writes. Empty,
missing, too-large, invalid name, unavailable storage, busy, and
corrupt/failed READ outcomes are distinguished. A failed read clears
the shell mount marker; unsupported filename syntax makes no READ.

Shell states 3 header,4 directory,5 lookup,6 file read,7 verified
stream; RAM189 mounted marker; output queue192..231 (40 words) and
private scratch232..243. Other state/regions unchanged. Keyboard
samples during a response/wait are dropped as in the basic shell.
HELP includes the two added commands. The Classic profile's MOUNT
reports unavailable without storage writes.

Verification: RED prior shell did not post native MOUNT header request
(independent CPU oracle). GREEN **85,867 actual full-top RTL checks**,
8,632-word ROM, exit 0. Real HPS keyboard and sector mailboxes with
packer-built synthetic volume: TYPE before mount, Classic unavailable,
actual MOUNT header+directory, lowercase name lookup, verified
mixed-case/multi-line output, nonprintable byte replacement, miss,
empty, >4 KiB refusal, invalid name no I/O, corrupted file rejected
before any output, mount invalidated. Independent oracle 11 scenarios
passed; basic shell ROM byte-identical and prior console/file oracles
PASS. Native DIR listing/writable storage/program load remain open.
No physical FPGA/SD test.

## Optional M6c3b native paginated DIR / MORE

    python3 Tools/build_atlas_os_boot.py --shell-dir build/atlas-shell-dir
    python3 Tools/test_atlas_os_boot.py --shell-dir
    python3 Tools/test_atlas_shell_dir_oracle.py

Includes MOUNT/TYPE. During a complete directory validation the guest
caches each validated name as length + eight packed words. This profile
alone reserves RAM6912..9215 (256 × 9 words), so internal application
RAM starts at 9216. Previously reserved file/font ranges stay unchanged.
Private RAM244 cache write pointer and 245 count; 246 next display
index, 247 cache entry cursor, 248 names left,249 name bytes remaining,
253 pending newline; reuses stream scratch 238,240..242 while listing.
The cache is refreshed on each full directory/lookup scan, and the
count invalidated if a later entry or checksum fails. The shell checks
mount marker, current verified filesystem status and count before
listing; no name is displayed from a failed/incomplete scan.

DIR starts at the first name and MORE advances the next page (up to 16
names per page); if none remain, reports END OF DIRECTORY. Empty
directory is explicit. Each page clears the text area only, preserving
the boot banner, then displays one name per row and MORE if another
page exists, followed by the prompt. No directory reread or host I/O
occurs during listing: this is a validated immutable-name snapshot.
Only names are listed at this milestone, not sizes or timestamps.
Case-sensitive canonical names render byte-for-byte, and existing
TYPE uses a fresh full verification before reading data.

Shell state8 is listing active; completed command outcome 16 page,
17 end,18 empty. MOUNT resets the page index; a failed MOUNT/read
invalidates shell mount state. The bounded clear remains synchronous
(IRQ continues but input sampling pauses). Larger-file streaming,
writable storage, application launch and actual physical hardware
remain separate gates.

M6c3b verification: RED previous MOUNT/TYPE profile recognized no DIR
in independent oracle. GREEN **128,345 actual full-top RTL checks**,
9,385-word ROM, exit 0. Real HPS keyboard and sector mailboxes;
canonical 17-name two-sector volume, exact cache names across sectors,
right reservation sentinel, first 16-name page then final MORE page
and end message, no storage I/O during cached listing, failed late
directory validation clears cache/mount, Classic unavailable, timer
and screen rendering. Independent CPU oracle 15 scenarios including
full 256-entry cache, empty, page transitions, cache failure, banner/
inactive preservation; MOUNT/TYPE ROM byte-identical and prior
directory/shell filesystem oracle regressions PASS. Read-only
native shell foundation usable in simulation, not physical boot.

## Optional M6p2 ATX1 interpreted program engine

    python3 Tools/build_atlas_os_boot.py --program build/atlas-program
    python3 Tools/test_atlas_program_guest.py
    python3 Tools/test_atlas_program_rtl.py

This opt-in profile appends the native interpreter to the complete,
byte-identical 9385-word shell-dir ROM (10511 words total). No RUN
command or automatic launch exists yet. The kernel caller will be
responsible for serialized ownership of the verified AtlasFS file
staging buffer and trusted return address. Entry ATX_RUN checks file
status 12, length, entire little-endian ATX1 header/code before
executing. The interpreter is real Hack assembly; no host program
execution, MMIO or data RAM execution.

| RAM word(s) | Program-profile-only use |
|---|---|
| 9216 | trusted kernel return PC |
| 9217 | status 0 running, 1 successful HALT, 2 format, 3 stack, 4 PC, 5 budget, 6 output |
| 9218..9220 | result, output byte count, ATX steps (zero on error) |
| 9221..9279 | private interpreter scratch/reserved |
| 9280..9343 | 64-word stack |
| 9344..9407 | 64 zero-initialized private locals |
| 9408..9663 | 256 buffered ASCII bytes, one byte per word |
| 9664..16383 | unreserved application RAM |

A fault returns status with zero result, output count and steps;
private memory is not published. Only HALT with exactly one stack
value sets success after the result fields are written. Local storage,
stack depth and output length reset at every invocation. Full static
validation includes unreachable operands and uses bounded absolute
instruction indices. PUTC only stages LF/printable ASCII, and no
kernel MMIO can be addressed. See Spec/atlas_program_v1.md.

M6p2 verification: host reference and independent Hack CPU instruction
oracle agree for 196 actual assembled guest cases with guarded
memory accesses. The same cases executed on real hack_cpu RTL with
behavioral ROM/RAM and a test-only reset trampoline: 1,005,902 retired
instructions, PASS. No real full top/physical board acceptance or
shell RUN integration; those are next.

## Optional M6p3 native RUN shell + runtime 0.3

    python3 Tools/build_atlas_os_boot.py --shell-run build/atlas-run
    python3 Tools/test_atlas_shell_run_oracle.py
    python3 Tools/test_atlas_os_boot.py --shell-run

RUN NAME accepts the same canonical case-insensitive AtlasFS filename
grammar as TYPE and shares its serialized MOUNT, lookup, and complete
verified READ path. No file bytes reach the interpreter on an I/O or
checksum error. Each recognized RUN clears the prior ATX publication;
VM format/runtime faults preserve a valid mount, media errors retain
the existing mount-invalidating behavior. RUN alone reports RUN NAME.
Successful execution streams the buffered ASCII bytes through the
real guest console, followed by RUN OK and four uppercase hexadecimal
return digits. Faults show ATX FORMAT, STACK, PC, BUDGET, or OUTPUT
without prior program output. Outcomes 19..24 respectively success
and the five ATX faults. Shell state 9 streams successful output.
RAM9664..9667 are private dispatch/prefix/index/nibble scratch; application
RAM starts at 9668. In this profile only, the 40-character HELP queue
uses RAM232 for its NUL terminator, after filename scratch is inactive.
Other profiles (including M6p2 interpreter-only) remain unchanged.
No host execution, file writes or raw media access.

The offline HTML runtime 0.3 embeds the actual 11512-word RUN ROM
and an original demo image with HELLO.ATX (prints text, returns 42)
and COUNT.ATX (native bounded loop counts 5 to 1). Open locally,
Start in Hack+, MOUNT, RUN HELLO.ATX, RUN COUNT.ATX.
Classic remains monochrome and cannot mount extended storage.
Neither functional runtime nor RTL simulation proves physical DDR
or HDMI timing.

### Experimental fixed-720p MODE shell profile

`python3 Tools/build_atlas_os_boot.py out --display720` builds the
opt-in text-console/API ROM with `MODE`, `MODE TEXT` and
`MODE GRAPHICS`. The two set commands require the optional capability
word at 0x6085 and write 0x6084 once. A cooperative bounded wait checks
the actual acknowledged source; a rejected or timed-out change returns
an error instead of success. With the graphics source selected the text
console still exists off-screen; type MODE TEXT to return. The standard
ROM and legacy 854 console profiles retain their original code.
See [display ABI](../../Spec/atlas_display_720_v1.md) for precise
register bits, reset and test limits. No physical full 720p HPS profile
or shared GUI/language API is implied by this experimental shell.

## Explicit native graphics API shell profile

    python3 Tools/build_atlas_os_boot.py build/atlas-gfx --graphics-api

This 11,881-word candidate links native TEXT/reset-base recovery,
ATX2 graphics API 1.1, trusted back-buffer drawing and frame
presentation. With the actual native 854×480 graphics / 720p
renderer and protected DDR model, full C-HPS co-simulation passed
MOUNT, malformed RUN (ATX GFX, 46), valid RUN (42, RGB332 blue/red
pixels), 170 accepted Timer IRQs and MODE TEXT restoring native
console output. The normal --display720 ROM remains byte-identical.
No physical Quartus/HDMI timing or DDR permission follows from this
test. Do not use a candidate ROM on unverified hardware.

## Experimental desktop shell and flexible graphics font

The desktop generator is a separate optional profile; it retains the
ordinary AtlasOS commands and extends them with DESKTOP and Escape
to the acknowledged text source. Use a locally installed licensed
font, e.g. FreeSans Regular, for the preferred proportional GUI:

    python3 Tools/build_atlas_os_boot.py build/atlas-desktop \
        --desktop-font /usr/share/fonts/truetype/freefont/FreeSans.ttf

The host importer requires Pillow and fontTools (tested versions
13.0.0 and 4.61.1). It does not modify the installed font or read
arbitrary files except the explicit font input. The builder generates
ROM source/hex and a 1280×720 reference PNG. The font software is not
bundled; see [font provenance](../fonts/README.md).
The separate glyph driver preserves transparent pixels and packed-byte
neighbors. FreeSans ROM 27,864 words; host tests prove exact A/B
frames, keyboard guard, Escape acknowledgement and failure handling.
Actual full native desktop raster and shell tests remain separate from
the already passed graphics API and glyph core tests; menus/icons
remain display-only. See [desktop design](../../Spec/atlas_desktop_demo_01.md)
and [glyph ABI](../../Spec/atlas_native_glyph.md).

## Experimental native monitor and bounded program buffer

Build the opt-in native text shell:

    python3 Tools/build_atlas_os_boot.py build/atlas-monitor --monitor

Use `MONITOR` for the short syntax guide, `ASM @32767` (result
`0x7FFF`), `ASM D=M+1;JGT` (result `0xFDD1`) and
`DISASM FDD1` (result `D=M+1;JGT`). The command words are
case-insensitive; canonical Hack mnemonics are case-sensitive.
DISASM accepts exactly four hexadecimal digits, optionally prefixed
with 0x. Numeric A instructions accept one to five decimal digits
and reject values above 32767. Only canonical C encodings are
accepted. Noncanonical ALU control combinations and reserved leading
bit patterns are rejected rather than assigned invented mnemonics.

The actual guest software is generated by
[atlas_monitor_asm.py](../../Tools/atlas_monitor_asm.py).
It uses RAM 14110..14139, the existing shell input and output queue.
This is a word conversion and staging tool, not an executable program loader.
`PUT mnemonic` appends one valid word to a 128-word in-memory buffer;
`LIST index` disassembles a zero-based staged word, `MONLEN` (`LEN`)
reports the count and `MONCLR` (`CLR`) logically empties it.
Invalid words and out-of-range indices leave the buffer unchanged,
and the count is checked before each address calculation. No arbitrary
address, symbols, labels, instruction execution, filesystem write,
or network terminal is exposed.
The default ROM is unchanged; opt-in monitor+compact desktop and
sound firmware remain under the 32768-word ROM limit.

### Optional named labels and forward references

```sh
python3 Tools/build_atlas_os_boot.py build/atlas-symbols --monitor-symbols
python3 Tools/test_atlas_monitor_symbols.py
python3 Tools/test_atlas_monitor_symbols_rtl.py
```

The separate optional symbol profile implies `--monitor`; the
existing single-word/buffer ROM remains byte-identical. Names contain
one to eight uppercase letters, digits or underscore, beginning with
a letter. There are 16 user labels; classical R0–R15, SP, LCL, ARG,
THIS, THAT, SCREEN and KBD resolve immediately and cannot be redefined.

```text
PUT @EXIT
LIST 0
PUT 0;JMP
LABEL EXIT
LIST 0
```

The first PUT stores a zero placeholder and pending symbol tag,
LIST refuses to show it as a resolved @0. LABEL sets its value to
the current word count (2) and patches matching entries only.
The final LIST prints @2. Duplicate labels, invalid names, full
symbol table, corrupt count and invalid addresses are rejected.
CLR logically discards both staged words and symbol entries.
No variables, file writes or arbitrary instruction execution.
The browser Symbol Runtime 0.7 may explicitly export a resolved
buffer as a standard ASCII .hack file; this is a PC download of
guest words, not a native guest disk write.

### Optional native hexadecimal ingress

`--monitor-import` implies the named-label monitor, and exposes
`PUTHEX 002A` / `PUTHEX 0x002A`. Four hex digits are converted
to one word and the guest's native canonical disassembler checks
the encoding before the word is committed. It then appends exactly
one word and clears that slot's pending tag. Invalid, full and
corrupt ranges are rejected. This is not a guest disk driver;
a PC or protected keyboard transport can deliver words through
ordinary monitor commands. Test the real guest/CPU RTL with:

    python3 Tools/test_atlas_monitor_hex_import.py
    python3 Tools/test_atlas_monitor_symbols_rtl.py --hex-import

## DIR wildcard extension (native Runtime 0.39)
`DIR *.BAS`, `DIR W*.*`, `DIR TEST?.C` and `DIR *.*` now
filter the validated directory snapshot case-insensitively in the
guest. MORE continues the same mask; DIR without an argument
lists everything. NO MATCHES and INVALID MASK are explicit.
The optional banked emulator profile extends the native shell,
preserves the SDK32 disk and is not a board programming file.
See [mask contract](../../Spec/atlas_dir_glob_v1.md).

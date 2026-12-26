# AtlasFS guest mount and file-reader sequence

The native guest owns the filesystem and program namespace. See the wire
format in `Spec/atlasfs_v1.md`. These are engineering gates, not claims
of completed functionality. The initial format is immutable; file
creation/updates (needed by Writer/BASIC) require a separately designed
writable revision and power-loss recovery protocol.

## M6b1 (header probe)

- Same guest program in Classic and Hack+, with Classic reporting
  unavailable and no MMIO writes.
- Through the M5c nonblocking READ mailbox, request LBA 0 and validate
  every fixed field, canonical directory geometry, reserved words,
  checksum, and signed-safe bounds. Publish status 2 **header only**.
- Valid header does not prove that the declared volume length exists,
  directory is intact, names/extents are canonical, or file data match.
  No file content is exposed.

## M6b2 (whole directory gate)

1. Add an explicit request to validate the directory after a validated
   header. Do not silently reinterpret status 2 as mounted. Invalidate
   any prior directory-valid state at new header probe/reset/error.
2. Stream every declared directory sector through M5c, starting at LBA 1.
   Keep the directory total word checksum, active entry count remaining,
   and next expected data LBA. Never use an unvalidated extent to issue
   additional reads. Keep direct sector and filesystem requests mutually
   exclusive. Continue foreground keyboard steps between requests and
   timer ISR throughout.
3. Validate marker/length/reserved words; empty extents canonical zero;
   nonempty extents start exactly at expected cursor, count equals
   ceil(32-bit byte size/512), and count <= total - cursor before adding.
   Use bounded signed-safe operations: v1 total max 32767 sectors.
   Validate all unused/trailing words zero, final cursor equals volume
   total, checksum matches header. An empty directory still has one
   zero-padded sector.
4. Validate every packed ASCII name byte including pad and first-byte
   restrictions. Check strict lexical ordering across all directory
   sectors using one saved eight-word name, comparing low byte first;
   never treat little-endian whole-word order as lexical order. The
   high byte can be compared masked/scaled without introducing an
   unsupported shift instruction. Do not publish a fully valid
   directory until all these checks pass. No content or execution yet.
5. Tests: actual CPU, synthetic HPS/DDR and real packer images. Empty,
   maximum count and cross-sector names, duplicate/unsorted names with
   recomputed checksums, malformed flags/characters/pad, zero/nonzero
   extent mismatch, overlap/hole, overflow/size-count disagreement,
   truncated directory, corrupt checksum and stale I/O. Verify no
   invalid data LBA read, no write commands. Distinguish reference
   codec host tests from physical HPS/SD proof.

## M6b3 (bounded lookup and read)

Suggested independent subgates: (a) canonical name lookup during a
second complete verified directory scan (retain candidate extent only
privately until all entries and checksum pass); (b) a bounded initial
file reader with explicitly reserved staging RAM, validating the whole
file checksum and EOF padding before availability, including zero-length
files. For larger files, design streaming checks separately before
expanding the limit. No implicit application memory reservation.

- Lookup by canonical name after a valid directory. Either stream
  directory again or use a specifically reserved metadata cache; do not
  consume application stack or RAM implicitly. Validate lookup result
  against immutable-image rules and current mount/session.
- A file reader tracks byte length and bounded sector cursor, never
  reads outside the validated extent; checksum across allocated words
  plus zero padding before publishing a complete validated file.
  A partial reader must clearly label unverified bytes and must never
  execute them. Empty files need no data read.
- Check backing length by actual sector reads; native v1 images stay
  read-only. Expose error/timeout/cancel separately.
- Test exact bytes across sector boundaries, odd final byte padding,
  missing names, zero-size files, malformed checksums, bounds and
  late host responses. No program launch until a separate loader has
  validated executable format and resource bounds.

## M6c onward

Expose an actual guest CLI and event/input API only after the above
gates. Initial commands can list/read/inspect files; no unsafe guest
writes or launch of unvalidated content. The HPS helper must never
mount or modify a raw card device on behalf of Atlas.

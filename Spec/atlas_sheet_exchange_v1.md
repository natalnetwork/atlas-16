# Atlas Sheet 0.1 offline worksheet model and ODS export

A PC/HPS-side pure reference for the future spreadsheet persistence
path. It intentionally does not implement the guest save/import
command, a device-side coherent snapshot service, an ODS importer
or drive access. The caller must supply an already coherent,
committed native state; neither the code fingerprint nor these
semantic tests authenticate its origin.

The only supported ATX3 executable is the exact Sheet 0.1 image
with SHA-256
727d9f6da1305473e019a7c489de985de8e6f0634f204806c4d55641a87283b6.
State is 64 local words followed by 66 memory words. Check the
24-word literal pool and extract V/F/L/R at memory offsets
6/15/24/33. Ignore transient UI locals, scratch and irrelevant
literal references. Independently evaluate the formula graph by
depth-first traversal; a cycle, dependency error or overflow
returns no value. Reject incorrect resolved/pending flags and
wrong resolved cached values. Unresolved old numbers are never
exposed as current data.

ASH1 proposed compact exchange model: exactly 62 bytes. Header
4-byte magic, version u16=1, cell count u16=9, followed by nine
6-byte little-endian records (kind u8, reserved u8=0, literal i16,
left u8, right u8). Literal kind 0 with magnitude <=999 and
zero references. Formula kind 1 (add) or 2 (subtract), zero literal
field, references 0..8. No cached values and no dependency/UI state
needed. Computed result bound +/-9999. Reject noncanonical
representation and truncation. This is not an authentication
format; later storage must provide its own integrity/transaction
guarantees. Existing disk format unchanged.

ODS export uses uncompressed first mimetype entry, content.xml,
and manifest, in a deterministic ZIP with no extraction or
external links. Atlas A..I map row-major to A1,B1,C1,A2,...,C3.
Each formula is saved as OpenFormula (e.g. of:=[.A1]+[.B1])
with independently computed integer cache. Unresolved cells
block ODS export because an office spreadsheet might recalculate
the different Atlas-specific overflow limit as a valid number.
ASH1 retains such formulas for later repair. No silent conversion
to values or cache leakage. No file is written by this reference:
the pure export returns bytes for a future authorized file service.

Primary references:
- https://docs.oasis-open.org/office/v1.2/os/OpenDocument-v1.2-os-part1.html
- https://docs.oasis-open.org/office/v1.2/os/OpenDocument-v1.2-os-part2.html
- https://docs.oasis-open.org/office/v1.2/os/OpenDocument-v1.2-os-part3.html

Verification: actual native ROM/ATX3 active bank and independent
AppMachine agree, correct literal/formulas, signed/cyclic
recoveries, cache/flags/image/pool/size/word mutations refused,
all prefix truncations and reserved fields rejected, stale
unresolved values excluded. 3,000 seeded graph models compared
to a separate iterative fixed-point oracle, encode/decode and
export/refusal. Independent Python standard-library ZIP/XML
inspection confirms all nine cell values, row/column mapped
formulas, manifest and uncompressed mimetype. Official schema
validation and actual office application opening are not yet
available in this environment; guest file service and physical
HPS/FPGA work remain open.

SheetX2 integration fixture: actual native ATX3 committed snapshot
feeds the real C durable FWR protocol on disposable regular-file
stores. Three commits (SHEET.ASH, SHEET.ODS and CYCLE.ASH),
exact content readback, journal/receipt agreement, duplicate
COMMIT result, retained original, existing filename refusal.
Unresolved ODS produces no bytes; injected blocked data sector
leaves the earlier worksheet and receipt unchanged. No new
production service or physical media access.

## SheetX3: strict subset import
A bounded, fail-closed host reference imports only the exact
three-member core package emitted here (stored or deflated XML;
first stored mimetype). Archive length and total expanded size
are each at most 65,536 bytes. Reject additional members,
duplicate names, multivolume/trailing archive data, unsupported
compression/encryption, corrupt CRC/deflate, non-file entries,
invalid manifest, DTD/entities, processing instructions and
namespace rebindings. XML element/depth and namespace counts
are bounded. Formula prefix must be in scope at the actual cell;
similar text or a sibling declaration is not enough.

Single Atlas Sheet table, exactly three ordinary rows of three
ordinary cells, canonical integer literal/cache, same-sheet
A1..C3 +/- formula only. No styles, repeated/covered cells,
additional tables, arbitrary names or unknown attributes. Reject
any displayed/cached value disagreeing with the independently
recomputed model, including cycle/overflow. No partial model
or file writes for an unsupported spreadsheet.

200 deterministic supported-model roundtrips, ZIP deflate and
valid formula namespace alias, XML indentation accepted;
scope-confusion, corrupt archive, unsupported formula/feature,
mismatched value/cache, malformed XML and oversized data refused.
This is not general ODS import; actual LibreOffice-produced
packages commonly include extra elements which this first subset
intentionally refuses. External office schema and re-save tests,
native open/save and physical device qualification remain open.

## SheetX4: fresh private worksheet reconstruction
A validated model becomes a bounded sequence of at most 70 existing
ordinary key events into an exclusively new, initially zero-valued
guest: skip untouched zeros, edit positive or negative literal values,
enter original formula references, then return selection to A.
This deliberately does not replay into a live sheet; any caller
must establish a fresh private guest and own its publish boundary.
The functional reference initializes a new pinned Sheet image, runs
all events, optionally selects GUI, and validates reconstructed
complete model and selection before returning. ERROR/overflow
semantics are retained by preserving formula definitions, not by
writing cached values or native RAM. No new capture or load/save
privilege, no guest filesystem change.

Actual native CPU instruction oracle and independent AppMachine
agree on 54 keys/44,718,118 instructions for ODS formula model and
17 keys/11,760,356 instructions for cyclic ASH1 model. Fresh banked
synchronous CPU/bridge/window separately verifies 18 events,
25,121,606 clocks, 12,508,790 retires, 3,398 external reads,
7,044 writes for the cyclic model. Actual physical/eventual guest
publish mechanism and measured board duration remain open.

The combined independent four-state test first exceeded the
300-second host test timeout (no design assertion reported);
the stage-only invocation therefore has a 600-second host budget.
Its rerun passed: 2 images, 74 events, 56,671,412 retired
instructions including loads/trampolines. The banked RTL and both
native functional event sequences above completed.

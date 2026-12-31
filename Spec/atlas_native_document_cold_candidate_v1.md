# DOS2bb — cold capture from committed, write-protected native state bank

DOS2ba linked an isolated save hook immediately after successful native
YIELD. That demonstrated the exact live Writer bytes but would add a
request test to every successful event if used in production. DOS2bb
instead makes capture a **separate cold operation** after ordinary event
return. The normal banked event source is byte-for-byte unchanged and
no timer, key or redraw path is modified. This is still an explicitly
isolated test candidate, not linked to the active AtlasOS or R4 kit.

`Tools/atlas_native_document_cold.py` generates the variant from the
existing DOS2az assembler with exact anchored transformations. Following
its busy and owner/mode/version/bank admission checks, it saves the
original selector in 3753, derives the active state bank 208 or 209
from committed selector 2806, adds write protection (bit 14), stores
expected selector 3754 and checks actual MMIO readback. 3755 records the
attempt to select. It reads length/caret at window offsets 0/1 and
characters at offset 64, validating and packing with the existing
serializer. No state-bank write or copy from the local event workspace
is needed. Recheck selector and source length as well as existing owner,
mode and version fields. Restore and verify original selector **before**
publication, retire scratch 3753..3755, then mark the snapshot valid.
On invalid data or detected mismatch, clear output and metadata before
restoring selector. If restoration fails a second time, stop with no
valid marker. If actual backend data access fails, the bank bridge
fail-stops in the read-only bank, no valid marker is published; no guest
resumes. Caller must quarantine/scrub after fail-stop before reuse.

The native CPU/bank simulation deliberately poisons the complete local
work area after each successful event and before cold capture; read and
write assertions deny workspace access. All captures derive the expected
ASCII data from the actual committed external Writer state. Successful
return verifies the old selector/read-only flag; synthetic delayed error
on first document character demonstrates no normal completion and zero
snapshot output. An invalid profile event and request 2 leave capture
storage untouched. The test removes the cold source transformation,
write protection, or selector restore individually; each must trigger
an executable assertion. The preexisting YIELD hook path can still be
run with no `--cold` to reproduce DOS2ba.

Still fixture-supplied: trusted owner and explicit request, version,
phase control. The metadata range now 3732..3755 overlaps the AES modal
phase and output 5500..6011 is shared foreground staging. No persistent
RAM reservation is made; real cold save must hold an exclusive lease
through capture, transfer and scrub, or use separate protected storage.
Native verified image identity, nonreusable version provider and HPS/FWR
consumption remain prerequisites. No SD/USB/FAT32 access or new SYS.

## Measured result (simulation)

`python Tools/test_atlas_native_document_commit.py --iverilog-root PATH --cold`
passed 22 ordinary Writer event retire-count pairs, each exactly matching
the independent instruction reference (including the three-instruction
fixture entry). Ten successful captures and one delayed read fail-stop;
5,120 packed-word comparisons. Total 5,269,853 simulated clocks,
2,192,435 retirements, 42,776 external reads and 47,635 writes. The cold
serializer consumed 57,813 retirements across the ten successes and one
failure. Each capture used the actual state bank; local work remained
poisoned. Three negative builds rejected: stale local source, missing
write protection, omitted selector restore. `--cold` omitted (DOS2ba
YIELD regression) again passed 22 events, ten captures, 5,120 words,
52,506 serializer retirements. No production performance or physical
storage result is implied.

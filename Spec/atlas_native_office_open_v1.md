# OfficeOpenN1: native typed OPEN receiver and cold ROM gate

The inverse private Office wire is implemented in a dedicated native
receiver. It accepts only fixed profile state sizes from ADC1/ADR1 v3
and writes no generic file address. The cold stage is 149 words. The
previous state and frame banks remain untouched until the verified
candidate is redrawn into the inactive pair.

## Native sequence

1. Reject a busy or incompatible owner/mode/profile before touching the
   receive stage. Reserve the private stage against concurrent SAVE.
2. Clear all 149 stage words, pin the trusted local identity and read
   coherent transport echo. Emit fixed requests for offsets in order.
3. Validate every whole reply CRC, operation, flags, boot, transport
   epoch, owner, version, next offset, total, receipt, session, freeze
   epoch, profile, count and reserved/padding bytes. Copy exactly the
   requested state words. Only acknowledge after validation.
4. Verify that the first 70 scratch words are zero and independently
   compute the full candidate CRC32. The commit request includes that
   exact CRC. Commit response carries no bytes; ACK precedes publication.
5. Use the existing common native VM redraw path with the typed source
   (not the old state bank). Publish the opposite state/frame pair,
   same mode. Scrub and independently read back all 149 stage words.
6. The complete cold ROM path saves/restores the original instruction
   page and queues the ordinary redraw path. The shared protected
   renderer can select page0; an indirect return must therefore land
   at a common guarded trampoline before jumping to page2. Do not
   store a page-local return address and assume the selector survived.
   Ordinary GUI/keyboard routes are unchanged. Unsuccessful cases
   before publication retain the old pair. If verification fails after
   import has started, status 4 means uncertain, not proof of unchanged
   application state. An idle mailbox after an already acknowledged
   frame still requires independent outer withdrawal and drain.

## Layout and test boundaries

The isolated ROM receiver and retired-event monitor are separate from
the full overlay link. The monitor observes initial scrub, ordered
stage writes, request identity, CRC verification, exact commit ACK,
bank change and final scrub from retired instructions. It refuses
mismatched owner/profile and never supplies general guest authority.
Its isolated PC/address parameters are not yet mapped to the production
overlay or coherently transported across the HPS clock domain.

The full opt-in cold gate uses page2, 15/31 gate/event, and the existing
persistent version/owner counter. The exact previous protected SAVE ROM
is pinned. No ordinary Ctrl+O/menu entry, file picker, real HPS adapter,
Quartus fit or physical I/O release is implied. The full linked image
was tested through an actual synchronous AFSB RTL mailbox and compiled
C route with independent host-model observations. Physical acceptance
and independently retired overlay witness remain separate.

ROM SHA256: `07d551942327dc7a998f78cbc0df73733c4eaf343799f13027c44e70c3d4b57a`.
Common 24,405/24,576 words (171 free); page2 6,907/8,192 words
(1,285 free); 8,014 free overlay words overall. Do not equate this
instruction-store allocation with a physical Quartus fit.

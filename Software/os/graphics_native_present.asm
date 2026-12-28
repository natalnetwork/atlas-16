// Trusted native frame presentation, proposed M7a3 driver.
// RAM13721 target A=0/B=1, RAM13722 current front A=0/B=1/reset=2.
// Ready token RAM13744=1 only after complete successful back drawing;
// RAM13745 trusted return PC. Result RAM13746:
// 0 success, 1 invalid/no token, 2 unsupported/IRQ active,
// 3 busy (no write), 4 post-request invalid/reject, 5 timeout.
// On post-request failure, front=3 (unknown), quarantine=1 at RAM13747.
// A request consumes ready token. Until recovery, FILL rejects front=3.
// Initial implementation owns VBlank IRQ exclusively with IRQ_CTRL=0.
// No raw base pointers, no new hardware services.
(GFX_NATIVE_PRESENT)
@13744
D=M
@1
D=D-A
@GFX_PRESENT_INVALID
D;JNE
@13721
D=M
@GFX_PRESENT_INVALID
D;JLT
@1
D=D-A
@GFX_PRESENT_INVALID
D;JGT
@13722
D=M
@GFX_PRESENT_INVALID
D;JLT
@2
D=D-A
@GFX_PRESENT_INVALID
D;JGT
@13721
D=M
@13722
D=D-M
@GFX_PRESENT_INVALID
D;JEQ
@24709
D=M
@GFX_PRESENT_UNSUPPORTED
D;JGE
@IRQ_CTRL
D=M
@GFX_PRESENT_UNSUPPORTED
D;JNE
@IRQ_STATUS
D=M
@1
D=D&A
@GFX_PRESENT_UNSUPPORTED
D;JNE
@BLIT_BUSY
D=M
@1
D=D&A
@GFX_PRESENT_BUSY
D;JNE
@VGA_STATUS
D=M
@1
D=D&A
@GFX_PRESENT_BUSY
D;JNE
@24709
D=M
@1
D=D&A
@GFX_PRESENT_BUSY
D;JNE
// No writes before preflight. Both allowed bases align at 65536 words.
@13721
D=M
@GFX_PRESENT_SURFACE_B
D;JNE
@4
D=A
@GFX_PRESENT_SURFACE
0;JMP
(GFX_PRESENT_SURFACE_B)
@8
D=A
(GFX_PRESENT_SURFACE)
@VGA_FB_BASE_HI
M=D
@VGA_FB_BASE_LO
M=0
@VGA_MODE
M=1
@13744
M=0
@VGA_COMMIT
M=1
// Wait for complete frame config snapshot ACK, not for a mere store.
@VGA_STATUS
D=A
@13748
M=D
@13749
M=1
@13750
M=0
@GFX_PRESENT_VGA_ACK
D=A
@13753
M=D
@GFX_PRESENT_WAIT
0;JMP
(GFX_PRESENT_VGA_ACK)
@VGA_STATUS
D=M
@6
D=D&A
@GFX_PRESENT_ERROR
D;JNE

// ACK from the coherent config mailbox is NOT sufficient proof that
// old prefetch replies have drained. With global interrupts disabled,
// clear the VBlank bit and observe TWO distinct post-ACK events.
// The first could have been the same frame's event crossing CDC;
// the later event ensures at least a full intervening frame.
@IRQ_PENDING
D=A
@13748
M=D
@8
D=A
@13749
M=D
@13750
M=D
@IRQ_ACK
M=D
@GFX_PRESENT_VBLANK1
D=A
@13753
M=D
@GFX_PRESENT_WAIT
0;JMP
(GFX_PRESENT_VBLANK1)
@8
D=A
@IRQ_ACK
M=D
@GFX_PRESENT_VBLANK2
D=A
@13753
M=D
@GFX_PRESENT_WAIT
0;JMP
(GFX_PRESENT_VBLANK2)
// MODE source selection is a separate coherent ACK. If already
// graphics, the selector accepts the same-mode request as a no-op.
@24708
M=1
@24709
D=A
@13748
M=D
@13749
M=1
@13750
M=0
@GFX_PRESENT_MODE_ACK
D=A
@13753
M=D
@GFX_PRESENT_WAIT
0;JMP
(GFX_PRESENT_MODE_ACK)
@24709
D=M
@GFX_PRESENT_ERROR
D;JGE
@7
D=D&A
@4
D=D-A
@GFX_PRESENT_ERROR
D;JNE
@13721
D=M
@13722
M=D
@13747
M=0
@13746
M=0
@GFX_PRESENT_RETURN
0;JMP

// Bounded common register-poll helper. RAM13748 address, 13749 mask,
// 13750 expected masked value; internal return PC 13753. Reset each
// wait budget to 8 * 32767 polls. No memory publication in this loop.
(GFX_PRESENT_WAIT)
@32767
D=A
@13751
M=D
@8
D=A
@13752
M=D
(GFX_PRESENT_POLL)
@13748
A=M
D=M
@13749
D=D&M
@13750
D=D-M
@GFX_PRESENT_WAIT_DONE
D;JEQ
@13751
MD=M-1
@GFX_PRESENT_POLL
D;JGT
@13752
MD=M-1
@GFX_PRESENT_TIMEOUT
D;JEQ
@32767
D=A
@13751
M=D
@GFX_PRESENT_POLL
0;JMP
(GFX_PRESENT_WAIT_DONE)
@13753
A=M
0;JMP

(GFX_PRESENT_INVALID)
@13746
M=1
@GFX_PRESENT_RETURN
0;JMP
(GFX_PRESENT_UNSUPPORTED)
@2
D=A
@GFX_PRESENT_STATUS
0;JMP
(GFX_PRESENT_BUSY)
@3
D=A
@GFX_PRESENT_STATUS
0;JMP
(GFX_PRESENT_ERROR)
@4
D=A
@GFX_PRESENT_QUARANTINE
0;JMP
(GFX_PRESENT_TIMEOUT)
@5
D=A
(GFX_PRESENT_QUARANTINE)
// The visible source may already have changed. Do not re-use any
// surface until explicit board/driver recovery.
@13746
M=D
@3
D=A
@13722
M=D
@13747
M=1
@GFX_PRESENT_RETURN
0;JMP
(GFX_PRESENT_STATUS)
@13746
M=D
(GFX_PRESENT_RETURN)
@13745
A=M
0;JMP

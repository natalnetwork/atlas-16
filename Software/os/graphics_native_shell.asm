// Candidate native shell-only integration. This caller accepts the
// kernel's one precise timer ISR, whose private data is RAM21/22.
// VBlank stays masked; no global IRQ disable/coalescing for drawing.
(GFX_SHELL_DISPATCH)
@GFX_SHELL_RESUME
D=A
@13762
M=D
@9217
D=M
@1
D=D-A
@GFX_SHELL_RESUME
D;JNE
@13963
D=M
@GFX_SHELL_EXECUTE
D;JEQ
// Before any real draw, rule out a foreign or in-service handler.
@IRQ_STATUS
D=M
@1
D=D&A
@GFX_EXEC_FAIL
D;JNE
@IRQ_CTRL
D=M
@GFX_SHELL_EXECUTE
D;JEQ
@IRQ_MASK
D=M
@4
D=D-A
@GFX_EXEC_FAIL
D;JNE
@IRQ_VECTOR2
D=M
@TIMER_ISR
D=D-A
@GFX_EXEC_FAIL
D;JNE
(GFX_SHELL_EXECUTE)
@GFX_NATIVE_EXECUTE
0;JMP

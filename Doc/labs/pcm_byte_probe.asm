// Isolated Hack+ lab only; guarded external scratch physical words
// 0x400..0x401 must be exclusively reserved, not live OS/framebuffer.
// Synthetic markers, not an audio recording. Four samples at 50 kHz.
@BANK_CTRL
M=0
@128
D=A
@29696 // 0x7400: bank 0 offset 0x400
M=D
@127
D=A
D=!D // 0xff80
@29697
M=D
@1024
D=A
@PCM0_ADDR_LO
M=D
@PCM0_ADDR_HI
M=0
@4
D=A
@PCM0_LEN
M=D
@1000
D=A
@PCM0_RATE
M=D
@255
D=A
@PCM0_VOL
M=D
@PCM0_CTRL
M=1
(POLL)
@PCM0_STATUS
D=M
@2 // BUSY
D=D&A
@POLL
D;JNE
@PCM0_STATUS
D=M
@R1
M=D // expected 4 (block done) or 8 (backend fault)
@PCM_ACK
M=1
(HALT)
@HALT
0;JMP

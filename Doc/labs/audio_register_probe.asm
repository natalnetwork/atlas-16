// Isolated Hack+ laboratory: configure one 1 kHz oscillator, no melody.
// 50 MHz nominal SYS. Keep output muted until the actual AV path is qualified.
// The short CPU loop is for register observation, not calibrated timing.
@SQ0_VOL
M=0
@25000
D=A
@SQ0_FREQ
M=D
@3
D=A
@SQ0_VOL
M=D
@100
D=A
@R0
M=D
(WAIT)
@R0
MD=M-1
@WAIT
D;JGT
@SQ0_VOL
M=0
@SQ0_FREQ
M=0
(HALT)
@HALT
0;JMP

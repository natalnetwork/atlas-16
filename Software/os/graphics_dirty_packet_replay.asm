// Isolated composition of pure packed decoder and existing masked word.
// This is ONLY a synthetic bench ABI, not linked to the protected ROM.
// Caller supplies the original dirty-word lease/target/acknowledged front
// and input 12021..12026. The packet format never conveys authority.
(DIRTY_PACKET_WORD)
@WDP_DECODED
D=A
@12020
M=D
@WD_PACKET_DECODE
0;JMP
(WDP_DECODED)
@12027
D=M
@WDP_NO_WRITE
D;JNE
// The decoder's zeroed error outputs cannot become a real word request.
@12028
D=M
@12002
M=D
@12029
D=M
@12003
M=D
@12030
D=M
@12004
M=D
@12031
D=M
@12005
M=D
@DIRTY_WORD
0;JMP
(WDP_NO_WRITE)
@12008
M=1
@12007
A=M
0;JMP

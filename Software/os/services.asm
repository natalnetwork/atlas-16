// Optional cooperative guest HAL profile. Called only after completed M5a.
// Timer IRQ source 2 only; Classic uses the same polling keyboard service.
(KERNEL_START)
@16
D=M
@5633
D=D-A
@KERNEL_CLASSIC
D;JNE
// Install handler and clear stale state before unmasking source 2.
@IRQ_CTRL
M=0
@IRQ_MASK
M=0
@TMR_CTRL
M=0
@TIMER_ISR
D=A
@IRQ_VECTOR2
M=D
// 49,999 reload cycles -> 50,000 clocks per expiry after initial expiry.
// The hardware reset counter starts at 65,535.
@15536
D=!A
@TMR_RELOAD
M=D
@TMR_STATUS
M=1
@4
D=A
@IRQ_ACK
M=D
@IRQ_MASK
M=D
@IRQ_CTRL
M=1
@TMR_CTRL
M=1
@2
D=A
@20
M=D
@KEY_POLL
0;JMP
(KERNEL_CLASSIC)
@20
M=1

// HPS mailbox exposes a current key, not an event FIFO. Report changed
// nonzero samples only; holding a key does not generate repeat events.
(KEY_POLL)
@KBD
D=M
@26
M=D
@23
D=D-M
@{{SERVICE_NEXT}}
D;JEQ
@26
D=M
@23
M=D
@{{SERVICE_NEXT}}
D;JEQ
@25
M=D
@24
M=M+1
@{{SERVICE_NEXT}}
0;JMP

// Non-nested precise entry/return preserves interrupted A, D and next PC.
// Only the two private timer words are modified; never touch foreground scratch.
(TIMER_ISR)
@21
MD=M+1
@TIMER_NO_CARRY
D;JNE
@22
M=M+1
(TIMER_NO_CARRY)
@TMR_STATUS
M=1
@4
D=A
@IRQ_ACK
M=D
@IRQ_RETURN
M=1
// Defensive trap if a return command ever retires without context restore.
(TIMER_TRAP)
@TIMER_TRAP
0;JMP

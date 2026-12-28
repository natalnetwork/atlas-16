// Opt-in cooperative desktop pointer path, called only when shell idle
// and the desktop keyboard guard is asserted. ESC wins over mouse.
// RAM14082 last event, 14083 event sequence, 14084 interactive desktop.
(SHELL_DESKTOP_POINTER_POLL)
@24
D=M
@156
D=D-M
@DESKTOP_POINTER_CHECK_ACTIVE
D;JEQ
@24
D=M
@156
M=D
@25
D=M
@140
D=D-A
@SHELL_MODE_TEXT
D;JEQ
(DESKTOP_POINTER_CHECK_ACTIVE)
@14084
D=M
@KEY_POLL
D;JEQ
@DESKTOP_POINTER_POLLED
D=A
@14070
M=D
@GFX_DESKTOP_INPUT_POLL
0;JMP
(DESKTOP_POINTER_POLLED)
@14071
D=M
@KEY_POLL
D;JEQ
@14082
M=D
@14083
M=M+1
@1
D=D-A
@SHELL_MODE_TEXT
D;JEQ
// All other regions are semantic events only, not hidden app launches.
@KEY_POLL
0;JMP

// FRAGMENT: use only with serialized native M5c+ kernel HAL.
// Does not wait, bypass HAL, access MMIO, or boot standalone.
@27
D=M
@SKIP_REQUEST
D;JNE
@31
D=M
@1
D=D-A
@SKIP_REQUEST
D;JEQ
@28
M=0
@29
M=0
@30
M=0       // default timeout
@27
M=1       // publish after all parameters
(SKIP_REQUEST)
// Continue normal kernel polling; do not spin waiting inside dispatcher.

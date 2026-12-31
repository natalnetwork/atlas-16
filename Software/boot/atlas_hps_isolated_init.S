/* MIT — first userspace diagnostic for an isolated, unqualified candidate.
 * Only inherited stdout is used, then the process sleeps. No device,
 * filesystem, network, shell, loader or reboot interface is opened.
 */
.syntax unified
.arch armv7-a
.arm
.section .text
.balign 4
.global _start
.type _start, %function
_start:
    mov r0, #1
    adr r1, message
    mov r2, #message_end-message
    mov r7, #4                  @ Linux ARM EABI write
    svc #0
1:  mov r7, #29                 @ Linux ARM EABI pause
    svc #0
    b 1b
message:
    .ascii "Atlas16 isolation-only userspace; no device admission.\n"
message_end:
.size _start, .-_start
.section .note.GNU-stack,"",%progbits

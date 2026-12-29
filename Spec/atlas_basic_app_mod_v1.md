# Atlas BASIC App 0.10 — signed infix MOD (SDK 0.31)

APP expressions accept `A MOD B` at the same precedence as `*` and `/`,
left associative. Unlike a nonnegative mathematical modulus, the
result is the signed remainder of division truncated toward zero.
Examples: `7 MOD 3=1`, `-7 MOD 3=-1`, `7 MOD -3=1`,
`-7 MOD -3=-1`, `-32768 MOD -1=0`. Operands are signed 16-bit words.
`10 MOD 4*3=6`; parentheses can change precedence. MOD is contextual:
previous legal scalar/array names MOD remain legal in operand position.

The existing shared 16-round ATX3 divider computes both quotient
and remainder. Only programs using MOD enable a second result path.
In that path scratch local 63 stores the original dividend sign;
the high bit of the local 62 return identifier selects remainder
instead of quotient, without an extra activation or call stack.
All operands are fully evaluated before the serial helper executes.
Remainder sign follows dividend, quotient sign is the XOR of operand
signs. Zero divisor faults APP_MEMORY and the native transaction
rolls back the entire event; the native batch interpreter separately
reports BASIC error 8. No ATX3 opcode, native ROM changes, hardware,
new services, or host evaluation. Division-only code remains identical.

CYCLE.BAS / CYCLE.ATX demonstrate a simple manual cyclic seconds counter,
not a real-time clock: initially 58, + advances to 59, F1 changes to GUI,
Next advances to 0; F1 returns to the same value in TEXT.

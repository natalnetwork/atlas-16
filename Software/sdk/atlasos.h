#ifndef ATLASOS_H
#define ATLASOS_H
/* Atlas C target contract, API v1. Not a host libc implementation.
 * Atlas C 0.3 bounded cross-compiler maps these symbols to ATX2 SYS intrinsics.
 * All returns are 16-bit guest words. PUTC takes ASCII/LF, returns void
 * and traps on invalid character or full output buffer. */
#include <stdint.h>
#define ATLASOS_ABI_V1 0x0100u
#define ATLASOS_CAP_CONSOLE 0x0001u
#define ATLASOS_SYS_ABI_VERSION 1u
#define ATLASOS_SYS_OS_VERSION 2u
#define ATLASOS_SYS_CAPABILITIES 3u
#define ATLASOS_SYS_CONSOLE_PUTC 4u
uint16_t atlasos_abi_version(void);
uint16_t atlasos_version(void);
uint16_t atlasos_capabilities(void);
void atlasos_putc(uint16_t code);
/* Compiler intrinsic: requires a literal, emits exactly its ASCII/LF bytes.
 * No guest pointer, string allocation or new system call. */
void atlasos_print_text(const char *literal);
/* Compiler-generated decimal formatting helpers; no new SYS IDs. */
void atlasos_print_int(int16_t value);
void atlasos_print_word(uint16_t value);
#endif

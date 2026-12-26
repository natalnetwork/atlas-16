#!/usr/bin/env python3
"""Instruction-level classic Hack oracle (host only, not a timing model).

Words are unsigned 16-bit values; arithmetic wraps; A and D retain all 16
bits. Both the program counter and the data address use the low 15 bits.
The host model initializes storage to zero for reproducible fixtures; this
does not specify FPGA RAM power-up behavior. Reserved addresses raise a
diagnostic rather than inventing peripheral semantics. No Hack+ extensions.
"""

MASK = 0xffff
ADDR = 0x7fff


class AddressError(ValueError):
    pass


class InstructionError(ValueError):
    pass


def alu(x, y, control):
    """Return the 16-bit result for all 64 six-bit ALU control combinations."""
    x, y = x & MASK, y & MASK
    if control & 32:
        x = 0
    if control & 16:
        x ^= MASK
    if control & 8:
        y = 0
    if control & 4:
        y ^= MASK
    result = ((x + y) if control & 2 else (x & y)) & MASK
    return result ^ MASK if control & 1 else result


def c_word(control, dest, jump=0, *, use_m=False):
    """Encode raw six-bit ALU control, destination, jump and a-bit."""
    if not (0 <= control < 64 and 0 <= dest < 8 and 0 <= jump < 8):
        raise InstructionError("C instruction field out of range")
    return 0xe000 | (int(bool(use_m)) << 12) | (control << 6) | (dest << 3) | jump


class Hack:
    def __init__(self):
        self.a = self.d = self.pc = self.keyboard = 0
        self.ram = [0] * 0x4000
        self.screen = [0] * 0x2000

    def read(self, address):
        address &= ADDR
        if address < 0x4000:
            return self.ram[address]
        if address < 0x6000:
            return self.screen[address - 0x4000]
        if address == 0x6000:
            return self.keyboard & MASK
        raise AddressError(f"reserved classic Hack address: {address:04x}")

    def write(self, address, value):
        address &= ADDR
        value &= MASK
        if address < 0x4000:
            self.ram[address] = value
        elif address < 0x6000:
            self.screen[address - 0x4000] = value
        elif address != 0x6000:
            raise AddressError(f"reserved classic Hack address: {address:04x}")
        # Keyboard is read-only; writing does not change input.

    def reset_pc(self):
        """Host helper for PC restart only; not a reset-timing simulation."""
        self.pc = 0

    def step(self, instruction):
        """Retire one word; all C-instruction effects use pre-step operands."""
        if not 0 <= instruction <= MASK:
            raise InstructionError(f"not a 16-bit word: {instruction}")
        next_pc = (self.pc + 1) & ADDR
        if instruction < 0x8000:
            self.a = instruction
        else:
            if instruction >> 13 != 7:
                raise InstructionError(f"invalid classic encoding: {instruction:04x}")
            old_a = self.a
            y = self.read(old_a) if instruction & 0x1000 else old_a
            out = alu(self.d, y, (instruction >> 6) & 63)
            dest = (instruction >> 3) & 7
            # Perform potentially invalid memory access before mutating registers.
            if dest & 1:
                self.write(old_a, out)
            if dest & 2:
                self.d = out
            if dest & 4:
                self.a = out
            sign_mask = 4 if out & 0x8000 else 2 if out == 0 else 1
            if instruction & 7 & sign_mask:
                next_pc = old_a & ADDR
        self.pc = next_pc

    def run(self, rom, cycles):
        """Run exactly a bounded number of instructions (no implicit halt)."""
        if not 0 <= cycles or len(rom) > 0x8000:
            raise ValueError("invalid cycle budget or ROM length")
        for _ in range(cycles):
            if not 0 <= self.pc < len(rom):
                raise InstructionError(f"PC outside supplied ROM: {self.pc:04x}")
            self.step(rom[self.pc])
        return cycles

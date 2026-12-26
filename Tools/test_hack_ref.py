#!/usr/bin/env python3
"""Independent expected-value fixtures for the classic Hack host model."""
import random
import unittest

from hack_ref import Hack, alu, c_word, AddressError, InstructionError


class ALUTests(unittest.TestCase):
    def test_documented_computations(self):
        # Independent arithmetic expressions, not the ALU's control-bit pipeline.
        expected = {
            0b101010: lambda d, y: 0,
            0b111111: lambda d, y: 1,
            0b111010: lambda d, y: -1,
            0b001100: lambda d, y: d,
            0b110000: lambda d, y: y,
            0b001101: lambda d, y: ~d,
            0b110001: lambda d, y: ~y,
            0b001111: lambda d, y: -d,
            0b110011: lambda d, y: -y,
            0b011111: lambda d, y: d + 1,
            0b110111: lambda d, y: y + 1,
            0b001110: lambda d, y: d - 1,
            0b110010: lambda d, y: y - 1,
            0b000010: lambda d, y: d + y,
            0b010011: lambda d, y: d - y,
            0b000111: lambda d, y: y - d,
            0b000000: lambda d, y: d & y,
            0b010101: lambda d, y: d | y,
        }
        values = [0, 1, 2, 0x7fff, 0x8000, 0x8001, 0xffff, 0x5555, 0xaaaa]
        rng = random.Random(16)
        values += [rng.randrange(65536) for _ in range(16)]
        for d in values:
            for y in values:
                for comp, expression in expected.items():
                    self.assertEqual(alu(d, y, comp), expression(d, y) & 0xffff,
                                     (d, y, comp))

    def test_all_control_combinations_truth_table(self):
        # A second formulation: preprocessing maps 2-bit controls directly
        # to [value, ~value, zero, all ones]; output negation is XOR.
        for x, y in [(0xaaaa, 0x5555), (0xffff, 1), (0x8000, 0x7fff), (0, 0)]:
            for control in range(64):
                u = (x, x ^ 65535, 0, 65535)[control >> 4]
                v = (y, y ^ 65535, 0, 65535)[(control >> 2) & 3]
                results = (u & v, u + v)
                want = (results[(control >> 1) & 1] & 65535) ^ (65535 if control & 1 else 0)
                self.assertEqual(alu(x, y, control), want)


class CPUTests(unittest.TestCase):
    def test_a_literal_and_pc_wrap(self):
        h = Hack()
        h.pc = 0x7fff
        h.step(0x7fff)
        self.assertEqual((h.a, h.d, h.pc), (0x7fff, 0, 0))

    def test_destinations_and_signed_jumps(self):
        # All 8 destinations × 8 jumps × negative/zero/positive.
        # Separate jump oracle (rather than checking decoder's sign mask).
        for out in [0xffff, 0x8000, 0, 1, 0x7fff]:
            signed = out if out < 32768 else out - 65536
            conditions = [False, signed > 0, signed == 0, signed >= 0,
                          signed < 0, signed != 0, signed <= 0, True]
            for dest in range(8):
                for jump, taken in enumerate(conditions):
                    h = Hack()
                    h.a, h.d, h.pc = 42, 7, 123
                    h.write(42, out)
                    h.step(c_word(0b110000, dest, jump, use_m=True))  # out=M
                    self.assertEqual(h.a, out if dest & 4 else 42)
                    self.assertEqual(h.d, out if dest & 2 else 7)
                    self.assertEqual(h.read(42), out)
                    self.assertEqual(h.pc, 42 if taken else 124)

                    self.assertEqual(h.read(43), 0)

    def test_memory_destination_enable(self):
        for dest in range(8):
            h = Hack()
            h.a, h.d = 42, 99
            h.write(42, 1234)
            h.step(c_word(0b001100, dest))
            self.assertEqual(h.read(42), 99 if dest & 1 else 1234)

    def test_encoding(self):
        self.assertEqual(c_word(0b110000, 2), 0xec10)
        self.assertEqual(c_word(0b110000, 2, use_m=True), 0xfc10)
        self.assertEqual(c_word(0b101010, 0, 7), 0xea87)

    def test_simultaneous_a_d_m_and_jump_use_old_a(self):
        h = Hack()
        h.a, h.d = 42, 99
        h.step(c_word(0b001100, 7, 7))  # AMD=D;JMP
        self.assertEqual((h.a, h.d, h.pc, h.read(42), h.read(99)),
                         (99, 99, 42, 99, 0))

    def test_address_low_15_bits_but_full_a_operand(self):
        h = Hack()
        h.step(1)
        h.step(c_word(0b110011, 4))  # A=-A
        self.assertEqual(h.a, 0xffff)
        h.step(c_word(0b110000, 2))  # D=A (full 16-bit)
        self.assertEqual(h.d, 0xffff)
        h.a = 0xc000
        h.step(c_word(0b001100, 1))  # M=D (uses low 15 bits)
        self.assertEqual(h.read(0x4000), 0xffff)
        h.step(c_word(0b101010, 0, 7))
        self.assertEqual(h.pc, 0x4000)

    def test_screen_read_modify_write_and_boundaries(self):
        h = Hack()
        for address in [0, 0x3fff, 0x4000, 0x5fff]:
            h.write(address, 0x8000)
            h.a = address
            h.step(c_word(0b110111, 1, use_m=True))
            self.assertEqual(h.read(address), 0x8001)
        self.assertEqual(h.read(1), 0)
        self.assertEqual(h.read(0x4001), 0)
        self.assertEqual(h.screen[0], 0x8001)
        self.assertEqual(h.screen[-1], 0x8001)

    def test_keyboard_read_only_and_reserved_access(self):
        h = Hack()
        h.keyboard = 65
        h.a = 0x6000
        h.step(c_word(0b110000, 2, use_m=True))
        self.assertEqual(h.d, 65)
        h.step(c_word(0b101010, 1))
        self.assertEqual(h.read(0x6000), 65)
        for address in [0x6001, 0x7fff, 0xffff]:
            with self.assertRaises(AddressError):
                h.read(address)
            with self.assertRaises(AddressError):
                h.write(address, 1)

    def test_invalid_instruction_and_rom_bounds(self):
        h = Hack()
        for ins in [0x8000, 0xc000, -1, 65536]:
            with self.assertRaises(InstructionError):
                h.step(ins)
        self.assertEqual((h.a, h.d, h.pc), (0, 0, 0))
        self.assertEqual(h.run([2, 0xec10, 3, 0xe090, 0, 0xe308], 6), 6)
        self.assertEqual(h.read(0), 5)
        with self.assertRaises(InstructionError):
            h.run([2], 1)
        self.assertEqual(h.pc, 6)

    def test_pc_reset_preserves_state(self):
        h = Hack()
        h.a, h.d, h.pc = 23, 45, 67
        h.write(0, 89)
        h.reset_pc()
        self.assertEqual((h.a, h.d, h.pc, h.read(0)), (23, 45, 0, 89))


if __name__ == "__main__":
    unittest.main(verbosity=2)

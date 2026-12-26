#!/usr/bin/env python3
"""Cross-language CLI regressions, including real output bytes, no hardware."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from hack_ref import Hack
from memory_map import load_map, symbols

ROOT = Path(__file__).resolve().parents[1]
JAVA_SOURCE = ROOT / "Software/atlas16/src/main/java"
PYTHON_ASM = ROOT / "Software/tools/hackasm.py"


class AssemblerBounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="atlas-asm-bounds-")
        cls.root = Path(cls.temp.name)
        cls.commands = {"Python": [sys.executable, str(PYTHON_ASM)]}
        javac = shutil.which("javac")
        java = shutil.which("java")
        if java and (javac or subprocess.run(
                [java, "--list-modules"], capture_output=True, text=True
        ).stdout.find("jdk.compiler@") >= 0):
            classes = cls.root / "classes"
            classes.mkdir()
            compiler = [javac] if javac else [java, "-m", "jdk.compiler/com.sun.tools.javac.Main"]
            # The bundled runtime may lack ct.sym; compile against its actual API.
            build = subprocess.run(compiler + ["-encoding", "UTF-8", "-d", str(classes)]
                                   + [str(p) for p in sorted(JAVA_SOURCE.rglob("*.java"))],
                                   capture_output=True, text=True)
            if build.returncode:
                raise RuntimeError(build.stdout + build.stderr)
            cls.commands["Java"] = [java, "-cp", str(classes),
                                    "br.com.natalnetwork.atlas16.Main", "asm"]
            print("Compiled all Java toolchain sources for current host runtime.")
        else:
            print("SKIP Java CLI: no Java compiler module or javac.")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def assemble(self, source, expected=None):
        for backend, base in self.commands.items():
            with self.subTest(backend=backend):
                with tempfile.TemporaryDirectory(dir=self.root) as directory:
                    src = Path(directory) / "test.asm"
                    out = src.with_suffix(".hack")
                    binary = src.with_suffix(".bin")
                    src.write_text(source, encoding="utf-8")
                    result = subprocess.run(base + [str(src), "-o", str(out), "--bin"],
                                            capture_output=True, text=True)
                    if expected is None:
                        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                        self.assertIn("Fehler:", result.stderr)
                        self.assertFalse(out.exists(), "invalid program emitted .hack")
                        self.assertFalse(binary.exists(), "invalid program emitted .bin")
                    else:
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                        lines = out.read_text().splitlines()
                        self.assertTrue(all(len(row) == 16 and set(row) <= {"0", "1"} for row in lines))
                        self.assertEqual([int(row, 2) for row in lines], expected)
                        self.assertEqual(binary.read_bytes(), b"".join(w.to_bytes(2, "big") for w in expected))

    def test_literals_and_predefined(self):
        self.assemble("@0\n@32767\n@00009\n@R15\n@SCREEN\n@KBD\n@PAD_BTN\n",
                      [0, 32767, 9, 15, 0x4000, 0x6000, 0x6460])

    def test_all_canonical_symbols(self):
        values = [(k,v) for k,v in symbols(load_map()).items() if v<=0x7fff]
        self.assemble("".join(f"@{k}\n" for k,v in values), [v for k,v in values])

    def test_symbol_and_repeat_variable(self):
        self.assemble("@end\n@Foo.$:1\n@Bar\n@Foo.$:1\n(end)\n@R1\n", [4, 16, 17, 16, 1])

    def test_unrepresentable_predefined(self):
        self.assemble("@PAD_CONNECTED\n")

    def test_decimal_overflow(self):
        for literal in ["32768", "-1", "2147483648", "99999999999999999999"]:
            with self.subTest(literal=literal):
                self.assemble("@" + literal + "\n")

    def test_malformed_symbol(self):
        for symbol in ["", "9abc", "two words", "+1", "--1", "0x8000", "é"]:
            with self.subTest(symbol=symbol):
                self.assemble("@" + symbol + "\n")

    def test_malformed_and_duplicate_labels(self):
        for source in ["(9abc)\n@0\n", "()\n@0\n", "(R0)\n@0\n",
                       "(loop)\n(loop)\n@0\n", "(two words)\n@0\n"]:
            with self.subTest(source=source):
                self.assemble(source)

    def test_maximum_rom_and_highest_label(self):
        self.assemble("@last\n" + "@0\n" * 32766 + "(last)\n@0\n",
                      [32767] + [0] * 32767)

    def test_rom_overflow_and_unrepresentable_end_label(self):
        self.assemble("@0\n" * 32769)
        self.assemble("@0\n" * 32768 + "(past_end)\n")

    def test_variable_space_ends_before_screen(self):
        source = "".join(f"@v{i}\n" for i in range(16368))
        self.assemble(source + "@v0\n", list(range(16, 16384)) + [16])
        self.assemble(source + "@overflow\n")

    def test_connected_mask_legal_sequence(self):
        expected = [32767, 0xec10, 0xe7d0]
        self.assemble("@32767\nD=A\nD=D+1\n", expected)
        machine = Hack()
        machine.run(expected, len(expected))
        self.assertEqual(machine.d, 0x8000)


if __name__ == "__main__":
    unittest.main(verbosity=2)

#!/usr/bin/env python3
"""Minimal, host-only baseline. Does not communicate with actual hardware."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable

def run(*args, expected=0):
    result = subprocess.run([str(a) for a in args], cwd=ROOT, capture_output=True, text=True)
    print(result.stdout + result.stderr, end="")
    assert result.returncode == expected, (args, result.returncode, expected)
    return result

def decode(path):
    rows = path.read_text().splitlines()
    assert all(len(word) == 16 and set(word) <= {"0", "1"} for word in rows)
    return [int(word, 2) for word in rows]

def fixture_vm(words):
    # Reference interpreter for this test only; not a full CPU or RTL validation.
    ram = [0] * 32768
    ram[0] = 256
    a = d = pc = 0
    for _ in range(len(words) + 8):
        ins = words[pc]
        pc += 1
        if ins < 0x8000:
            a = ins
            continue
        assert ins >> 13 == 7, "invalid C instruction"
        old_a = a
        x, y = d, ram[old_a & 0x7fff] if ins & 0x1000 else old_a
        comp = (ins >> 6) & 63
        if comp & 32: x = 0
        if comp & 16: x = ~x & 0xffff
        if comp & 8: y = 0
        if comp & 4: y = ~y & 0xffff
        out = (x + y if comp & 2 else x & y) & 0xffff
        if comp & 1: out = ~out & 0xffff
        dest = (ins >> 3) & 7
        if dest & 4: a = out
        if dest & 2: d = out
        if dest & 1: ram[old_a & 0x7fff] = out
        flags = (4 if out & 0x8000 else 2 if out == 0 else 1)
        if ins & 7 & flags: pc = old_a & 0x7fff
    return ram

def main():
    asm = ROOT / "Software/tools/hackasm.py"
    vm = ROOT / "Software/tools/vm2asm.py"
    with TemporaryDirectory(prefix="atlas16-m0-") as tmp:
        p = Path(tmp)
        (p / "Add.asm").write_text("@2\nD=A\n@3\nD=D+A\n@0\nM=D\n")
        run(PYTHON, asm, p / "Add.asm", "-o", p / "Add.hack", "--bin")
        assert decode(p / "Add.hack") == [2, 0xec10, 3, 0xe090, 0, 0xe308]
        assert (p / "Add.bin").stat().st_size == 12
        print("PASS: Assembler fixture and binary length")
        (p / "Stack.vm").write_text("push constant 7\npush constant 8\nadd\npop temp 0\n")
        run(PYTHON, vm, p / "Stack.vm", "--no-bootstrap", "-o", p / "Stack.asm")
        run(PYTHON, asm, p / "Stack.asm", "-o", p / "Stack.hack")
        mem = fixture_vm(decode(p / "Stack.hack"))
        assert mem[5] == 15 and mem[0] == 256, (mem[5], mem[0])
        print("PASS: VM arithmetic and temp segment in bounded reference fixture")
        (p / "Bad.asm").write_text("@32768\n")
        run(PYTHON, asm, p / "Bad.asm", "-o", p / "Bad.hack", expected=1)
        assert not (p / "Bad.hack").exists()
        print("PASS: Numeric A literal out of range rejected")
        (p / "Pad.asm").write_text("@PAD_CONNECTED\n")
        result = subprocess.run([PYTHON, str(asm), str(p/"Pad.asm"), "-o", str(p/"Pad.hack")], cwd=ROOT, capture_output=True, text=True)
        if result.returncode == 0 and decode(p / "Pad.hack") == [0x8000]:
            print("KNOWN FAIL: PAD_CONNECTED bypasses A-literal range and emits invalid instruction")
        elif result.returncode != 0:
            print("PASS: invalid PAD_CONNECTED A literal rejected")
        else:
            raise AssertionError("Unexpected PAD_CONNECTED behavior")
        gcc = shutil.which("gcc")
        if gcc:
            for path in ["Tools/hps_load.c", "Software/tools/input_daemon.c"]:
                run(gcc, "-std=c11", "-D_DEFAULT_SOURCE", "-Wall", "-Wextra", "-O2", ROOT/path, "-o", p/Path(path).stem)
            print("PASS: Linux host C builds (binaries not executed)")
        else:
            print("SKIP: GCC unavailable")
        for tool in ["iverilog", "vvp", "verilator", "quartus_sh", "javac", "mvn"]:
            print(f"TOOL {tool}: {shutil.which(tool) or 'unavailable'}")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Run classic CPU differential simulation with a deterministic host oracle.

Usage: python3 Tools/test_hack_rtl.py [--iverilog-root /path/to/extracted/usr]
The test drives the instruction and memory inputs; it does not simulate ROM,
RAM, mode switching, top-level clocks or peripherals.
"""
from pathlib import Path
import argparse
import random
import shutil
import subprocess
import tempfile

from hack_ref import Hack, alu, c_word

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TOOL = ROOT.parent / "toolchain/iverilog/usr"


def vectors():
    """Expected signals before edge; A,D,PC after edge. Stimulus only uses ports."""
    h = Hack()
    rows = []

    def emit(instruction, mem_in=0):
        addr = h.a & 0x7fff
        # CPU bench supplies M directly as a port, not a memory DUT.
        if addr < 0x6000:
            h.write(addr, mem_in)
        elif addr == 0x6000:
            h.keyboard = mem_in
        writing = int(instruction >= 0xe000 and bool(instruction & 8))
        y = mem_in if (instruction & 0x9000) == 0x9000 else h.a
        expected_out = alu(h.d, y, (instruction >> 6) & 63)
        h.step(instruction)
        rows.append((instruction, mem_in, addr, writing, expected_out, h.a, h.d, h.pc))

    rng = random.Random(0xA716)
    values = [0, 1, 0xffff, 0x7fff, 0x8000, 0x8001, 0x5555, 0xaaaa]

    # Test each combination of 64 ALU controls, a, 8 destinations and 8 jumps.
    # Set A and D through ordinary instructions, including high-bit A aliases.
    for use_m in (False, True):
        for comp in range(64):
            for dest in range(8):
                for jump in range(8):
                    x = values[(comp + dest + jump) % len(values)]
                    address = rng.randrange(0x6000) | (0x8000 if jump & 1 else 0)
                    mem_in = values[(comp + jump) % len(values)] if dest & 1 else rng.randrange(65536)
                    emit(1)
                    emit(c_word(0b110000, 2, use_m=True), x)  # D=M
                    emit(2)
                    emit(c_word(0b110000, 4, use_m=True), address)  # A=M
                    emit(c_word(comp, dest, jump, use_m=use_m), mem_in)

    # Explicit all-jump sign matrix driven by D, plus simultaneous AMD/jump.
    for value in values[:6]:
        for jump in range(8):
            emit(1)
            emit(c_word(0b110000, 2, use_m=True), value)
            emit(42)
            emit(c_word(0b001100, 7, jump))
    emit(32767)
    emit(c_word(0b101010, 0, 7))  # PC = 32767
    emit(0)                         # PC wraps to 0
    assert h.pc == 0
    return rows


def run_checked(cmd, **kwargs):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run([str(i) for i in cmd], check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root", type=Path,
                        help="usr directory of a locally extracted Icarus package")
    args = parser.parse_args()
    installed = args.iverilog_root or (DEFAULT_TOOL if DEFAULT_TOOL.exists() else None)
    if installed is not None:
        ivl = installed.resolve()
        libs = ivl / "lib/x86_64-linux-gnu/ivl"
        compiler = [ivl / "bin/iverilog", "-B", libs]
        simulator = [ivl / "bin/vvp", "-M", libs]
    else:
        compiler = [shutil.which("iverilog")]
        simulator = [shutil.which("vvp")]
        if not all(compiler + simulator):
            parser.error("Icarus Verilog is required; use --iverilog-root or install it.")
    with tempfile.TemporaryDirectory(prefix="atlas-hack-rtl-") as directory:
        work = Path(directory)
        rows = vectors()
        vf = work / "cpu.vec"
        with vf.open("w", encoding="ascii") as out:
            out.write(str(len(rows)) + "\n")
            for row in rows:
                out.write(" ".join(f"{value:04x}" for value in row) + "\n")
        print(f"Generated {len(rows)} deterministic instruction vectors.", flush=True)
        for tb in ("tb_hack_cpu", "tb_hack_vectors"):
            image = work / f"{tb}.vvp"
            run_checked(compiler + ["-g2005-sv", "-s", tb, "-o", image,
                                    ROOT / "Hardware/hack_cpu.sv",
                                    ROOT / f"Hardware/{tb}.sv"])
            run_checked(simulator + [image] +
                        ([f"+vectors={vf}"] if tb == "tb_hack_vectors" else []))


if __name__ == "__main__":
    main()

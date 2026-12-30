"""Isolated eight-bank synchronous RTL: no board, MMIO or physical fit."""
from pathlib import Path
import tempfile, subprocess, shutil, sys

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "Software/tools"))
from hackasm import first_pass, second_pass

def fixture():
    # Different marker and common return for each page, with a precise IRQ
    # after the final bank's @destination. IRQ explicitly reads selector.
    words = [((a * 73) ^ 0xa5a5 ^ ((a >> 16) * 0x6b7d)) & 65535
             for a in range(90112)]
    def at(offset, source):
        lines = source.splitlines()
        code = [int(w, 2) for w in second_pass(lines, first_pass(lines))]
        words[offset:offset+len(code)] = code
    for bank in range(8):
        at(bank * 32, f"@{bank}\nD=A\n@25760\nM=D\n@24576\n0;JMP")
        end = f"@{(bank+1)*32}\n0;JMP" if bank < 7 else "@32767\n0;JMP"
        at(24576 + bank*8192, f"@{100+bank}\nD=A\n@{16+bank}\nM=D\n{end}")
    at(0x100, "@25760\nD=M\n@32\nM=D\n@33\nM=M+1\n@25717\nM=1")
    words[-1] = 0x7373
    return words

def main():
    with tempfile.TemporaryDirectory() as d:
        tb = Path(d) / "tb"
        tool = ROOT.parent / "toolchain/iverilog/usr"
        lib = tool / "lib/x86_64-linux-gnu/ivl"
        cc = [str(tool / "bin/iverilog"), "-B", str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vv = [str(tool / "bin/vvp"), "-M", str(lib)] if tool.exists() else [shutil.which("vvp")]
        subprocess.run(cc + ["-g2012", "-s", "tb_atlas_instruction_overlay8", "-o", str(tb),
                            str(ROOT / "Hardware/atlas_instruction_overlay.sv"),
                            str(ROOT / "Hardware/tb_atlas_instruction_overlay8.sv")], check=True)
        subprocess.run(vv + [str(tb)], check=True, timeout=180)
        rom = Path(d) / "fixture.hex"
        rom.write_text("".join(f"{word:04x}\n" for word in fixture()))
        subprocess.run(cc + ["-g2012", "-s", "tb_atlas_instruction_overlay8_cpu", "-o", str(tb),
                            str(ROOT / "Hardware/atlas_instruction_overlay.sv"),
                            str(ROOT / "Hardware/hack_cpu.sv"),
                            str(ROOT / "Hardware/tb_atlas_instruction_overlay8_cpu.sv")], check=True)
        subprocess.run(vv + [str(tb), f"+fixture={rom}"], check=True, timeout=180)

if __name__ == "__main__":
    main()

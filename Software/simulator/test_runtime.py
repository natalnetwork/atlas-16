#!/usr/bin/env python3
"""Differential checks against the existing independent Hack CPU oracle and assembler."""
import json
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
from test_hack_rtl import vectors

spec = importlib.util.spec_from_file_location("hackasm", ROOT / "Software/tools/hackasm.py")
assembler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(assembler)

def main():
    fixture = ["@R0", "D=M", "@variable", "M=D", "@loop", "0;JMP",
               "(loop)", "@SCREEN", "@KBD"]
    for comp in assembler.COMP_TABLE:
        for dest in assembler.DEST_TABLE:
            for jump in assembler.JUMP_TABLE:
                fixture.append((dest + "=" if dest else "") + comp + (";" + jump if jump else ""))
    expected = [int(word, 2) for word in assembler.second_pass(fixture, assembler.first_pass(fixture))]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "fixtures.json"
        path.write_text(json.dumps({"vectors": vectors(), "assembly": "\n".join(fixture),
                                    "expected": expected}), encoding="utf-8")
        subprocess.run([sys.executable, str(HERE / "build.py"), "--check"], check=True, cwd=HERE)
        subprocess.run(["node", "test.cjs", str(path)], check=True, cwd=HERE)
        subprocess.run(["node", "test_ui.cjs"], check=True, cwd=HERE)

if __name__ == "__main__":
    main()

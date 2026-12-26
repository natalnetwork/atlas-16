#!/usr/bin/env python3
"""Rebuild the standalone Classic Runtime from the canonical assembler tables."""
import ast
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def build():
    source = ROOT / "Software/tools/hackasm.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    tables = {}
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in ("COMP_TABLE", "DEST_TABLE", "JUMP_TABLE")):
            tables[node.targets[0].id] = ast.literal_eval(node.value)
    assert len(tables) == 3
    tables["PREDEFINED"] = {
        **{f"R{i}": i for i in range(16)}, "SP": 0, "LCL": 1, "ARG": 2,
        "THIS": 3, "THAT": 4, "SCREEN": 0x4000, "KBD": 0x6000,
    }
    template = (HERE / "template.html").read_text(encoding="utf-8")
    return template.replace("__TABLES__", json.dumps(tables))

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = HERE / "Atlas-16-Classic-Runtime-0.1.html"
    output = build()
    if args.check:
        assert path.read_text(encoding="utf-8") == output, "generated runtime out of date"
        print("PASS generated runtime matches canonical assembler tables")
    else:
        path.write_text(output, encoding="utf-8")

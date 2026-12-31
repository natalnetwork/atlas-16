"""Produce a self-contained offline demonstration from real assembled words."""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path
BASE=Path(__file__).resolve().parent
def build(output):
    with tempfile.TemporaryDirectory() as tmp:
        rom=Path(tmp)/"demo.hack"
        subprocess.run([sys.executable,str(BASE.parent/"tools/hackasm.py"),str(BASE/"visual_trace_demo.asm"),"-o",str(rom)],check=True)
        words=[int(line,2) for line in rom.read_text().splitlines()]
    source=(BASE/"visual_trace_demo.asm").read_text().splitlines()
    mapping=[];marker=None
    for n,line in enumerate(source,1):
        if line.startswith("// @trace "):
            marker=line.removeprefix("// @trace ");continue
        if not line or line.startswith("//") or line.startswith("("):continue
        pc=len(mapping);mapping.append(dict(pc=pc,word=words[pc],line=n,source=line,trigger=marker));marker=None
    assert len(mapping)==len(words) and marker is None
    h=(BASE/"visual_trace_demo_template.html").read_text().replace("/* PLUS_CORE */",(BASE/"plus_core.js").read_text()).replace("/* TRACE_CORE */",(BASE/"visual_trace_core.js").read_text()).replace("/* TRACE_MAP */",json.dumps(mapping))
    output.write_text(h)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);build(p.parse_args().output)

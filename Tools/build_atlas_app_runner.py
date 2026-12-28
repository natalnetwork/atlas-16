#!/usr/bin/env python3
"""Build standalone offline runner for actual isolated native ATX3 guest."""
from pathlib import Path
import argparse,base64,json,html,sys
from build_atx3_native import payload
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/sdk"))
from atlas_basic_app import compile_app
def build(output,*,examples_dir=None):
    sdk=ROOT/"Software/sdk";source=ROOT/"Software/apps"
    text=(source/"atlas_app_runner_template.html").read_text()
    font=[int(line,16) for line in (ROOT/"Hardware/experimental/atlas_native12x21.hex").read_text().splitlines()]
    assert len(font)==8192
    examples={}
    for name in ("COUNTER","BUFFER","ARITH"):
        raw=compile_app((sdk/(name+".BAS")).read_text())
        examples[name]=base64.b64encode(raw).decode("ascii")
        if examples_dir is not None:
            Path(examples_dir).mkdir(parents=True,exist_ok=True)
            (Path(examples_dir)/(name+".ATX3")).write_bytes(raw)
    for key,value in {
        "@@VM@@":(source/"atlas_app_native.js").read_text(),
        "@@ROM@@":json.dumps(payload(),separators=(",",":")),
        "@@EXAMPLES@@":json.dumps(examples,separators=(",",":")),
        "@@FONT@@":json.dumps(font,separators=(",",":")),
        "@@FONT_LICENSE@@":html.escape((ROOT/"Software/fonts/Liberation-OFL.txt").read_text()),
    }.items():
        assert text.count(key)==1;text=text.replace(key,value)
    Path(output).write_text(text)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--examples-dir",type=Path);a=p.parse_args();build(a.output,examples_dir=a.examples_dir)

#!/usr/bin/env python3
"""Generic structural check of timing-R3 arbiter; not Quartus timing."""
import argparse,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--yosys",default="yosys")
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/"shape.json"
        subprocess.run([a.yosys,"-Q","-T","-q","-p",
            f'read_verilog -sv "{ROOT}/Hardware/atlas_mem_burst_arbiter.sv"; '
            f'hierarchy -check -top atlas_mem_burst_arbiter -chparam MASTERS 5; '
            f'proc; opt; check -assert; write_json "{out}"'],check=True)
        cells=json.loads(out.read_text())["modules"]["atlas_mem_burst_arbiter"]["cells"]
        forbidden={"$mul","$mod","$div","$modfloor","$divfloor","$dlatch","$adlatch"}
        assert not any(c["type"] in forbidden for c in cells.values())
        print("PASS five-master registered descriptor arbiter, no dynamic multiply/mod/div or latch")
if __name__=="__main__":main()

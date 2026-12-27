#!/usr/bin/env python3
"""Generic Yosys memory-collection gate; not a Quartus/Fitter or timing run."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
EXPECTED={
    "WIDTH":8,"SIZE":8192,"RD_PORTS":1,"WR_PORTS":1,
    "RD_CLK_ENABLE":1,"WR_CLK_ENABLE":1,
}


def check_shape(data):
    cells=data["modules"]["atlas_ne2000_probe"]["cells"]
    for lane in ("ram_lo","ram_hi"):
        cell=cells.get(lane)
        if not cell or cell["type"]!="$mem_v2":
            raise ValueError(f"{lane} missing collected memory")
        parameters=cell["parameters"]
        actual={k:int(parameters[k],2) for k in EXPECTED}
        if actual!=EXPECTED:
            raise ValueError(f"{lane}: incompatible memory shape {actual}")
        if set(parameters["INIT"])!={"x"}:
            raise ValueError(f"{lane}: unexpected SRAM initialization")
    return "PASS two 8192x8 collected memories, one clocked read and one clocked write each"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--yosys",default="yosys")
    parser.add_argument("--source",type=Path,default=ROOT/"Hardware/atlas_ne2000_probe.sv")
    parser.add_argument("--enable-frame",action="store_true",help="also collect the frame-capable datapath")
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="atlas-ne2000-shape-") as tmp:
        out=Path(tmp)/"shape.json"
        # Quote paths for Yosys, and use no technology mapping.
        command=(f'read_verilog -sv "{args.source.resolve()}"; '+
                 ('chparam -set ENABLE_FRAME 1 atlas_ne2000_probe; ' if args.enable_frame else '')+
                 'hierarchy -top atlas_ne2000_probe; proc; opt; memory -nomap; '
                 f'opt; check -assert; write_json "{out}"')
        subprocess.run([args.yosys,"-Q","-T","-q","-p",command],cwd=ROOT,check=True)
        print(check_shape(json.loads(out.read_text())))

if __name__=="__main__":main()

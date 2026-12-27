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


def check_rx_stage(data,top="atlas_ne2000_rx_stage"):
    cells=data["modules"][top]["cells"]
    mem=[(name,cell) for name,cell in cells.items() if cell["type"]=="$mem_v2"]
    if len(mem)!=1 or mem[0][0]!="payload":
        raise ValueError("expected exactly one payload memory")
    parameters=mem[0][1]["parameters"]
    expected={**EXPECTED,"SIZE":1514}
    actual={k:int(parameters[k],2) for k in expected}
    if actual!=expected or set(parameters["INIT"])!={"x"}:
        raise ValueError(f"incompatible staging memory shape {actual}")
    return "PASS 1514x8 payload memory, one clocked read and one clocked write"

def check_rx_frontend(data):
    memories={}
    for name,module in data["modules"].items():
        for cellname,cell in module["cells"].items():
            if cell["type"] in ("$dlatch","$adlatch"):
                raise ValueError(f"{name}.{cellname}: inferred latch")
            if cell["type"]!="$mem_v2":
                continue
            p=cell["parameters"]
            if cellname in ("ram_lo","ram_hi","payload"):
                want={**EXPECTED,"SIZE":1514 if cellname=="payload" else 8192}
                actual={k:int(p[k],2) for k in want}
                if actual!=want or set(p["INIT"])!={"x"} or cellname in memories:
                    raise ValueError(f"{name}.{cellname}: incompatible memory shape {actual}")
                memories[cellname]=actual
            elif int(p["SIZE"],2)>16:
                # The probe already has two 16-entry register arrays and
                # a small constant PROM lookup; no other large memory.
                raise ValueError(f"{name}.{cellname}: unexpected large memory")
    if set(memories)!={"ram_lo","ram_hi","payload"}:
        raise ValueError(f"missing frontend memories: {memories.keys()}")
    return "PASS composed RX frontend: two 8192x8 lanes and 1514x8 stage, no latches"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--yosys",default="yosys")
    parser.add_argument("--source",type=Path)
    parser.add_argument("--rx-stage",action="store_true",help="collect standalone RX staging memory")
    parser.add_argument("--enable-frame",action="store_true",help="also collect the frame-capable datapath")
    parser.add_argument("--enable-rx-commit",action="store_true",help="collect RX publication and frame datapath")
    parser.add_argument("--rx-frontend",action="store_true",help="collect composed RX frontend")
    parser.add_argument("--tx-snapshot",action="store_true",help="collect standalone TX snapshot memory")
    parser.add_argument("--enable-tx",action="store_true",help="collect optional TX reservation and byte lease")
    parser.add_argument("--tx-frontend",action="store_true",help="collect composed TX frontend")
    args=parser.parse_args()
    if args.tx_frontend and any((args.enable_frame,args.enable_rx_commit,args.rx_stage,args.rx_frontend,args.tx_snapshot,args.enable_tx)):
        parser.error("select independent TX frontend mode")
    if args.enable_tx and any((args.enable_frame,args.enable_rx_commit,args.rx_stage,args.rx_frontend,args.tx_snapshot)):
        parser.error("select independent TX-enabled probe mode")
    if (args.rx_stage and (args.enable_frame or args.enable_rx_commit or args.rx_frontend)) or (args.rx_frontend and (args.enable_frame or args.enable_rx_commit)):
        parser.error("select an independent probe, stage or frontend mode")
    if args.tx_snapshot and any((args.enable_frame,args.enable_rx_commit,args.rx_stage,args.rx_frontend)):
        parser.error("select independent TX snapshot mode")
    top="atlas_ne2000_tx_frontend" if args.tx_frontend else "atlas_ne2000_tx_snapshot" if args.tx_snapshot else "atlas_ne2000_rx_frontend" if args.rx_frontend else "atlas_ne2000_rx_stage" if args.rx_stage else "atlas_ne2000_probe"
    source=args.source or ROOT/"Hardware"/(top+".sv")
    with tempfile.TemporaryDirectory(prefix="atlas-ne2000-shape-") as tmp:
        out=Path(tmp)/"shape.json"
        # Quote paths for Yosys, and use no technology mapping.
        sources=[source]
        if args.tx_snapshot or args.enable_tx:sources.append(ROOT/"Hardware/atlas_ne2000_tx_plan.sv")
        if args.tx_frontend:
            sources.extend(ROOT/"Hardware"/(name+".sv") for name in ("atlas_ne2000_probe","atlas_ne2000_tx_snapshot","atlas_ne2000_tx_plan"))
        if args.rx_frontend:
            sources.extend(ROOT/"Hardware"/(name+".sv") for name in
                ("atlas_ne2000_rx_stage","atlas_ne2000_rx_writer","atlas_ne2000_rx_plan","atlas_ne2000_probe"))
        files=" ".join(f'"{p.resolve()}"' for p in sources)
        command=(f'read_verilog -sv {files}; '+
                 ('chparam -set ENABLE_FRAME 1 atlas_ne2000_probe; ' if args.enable_frame or args.enable_rx_commit or args.enable_tx else '')+
                 ('chparam -set ENABLE_RX_COMMIT 1 atlas_ne2000_probe; ' if args.enable_rx_commit or args.enable_tx else '')+
                 ('chparam -set ENABLE_TX 1 atlas_ne2000_probe; ' if args.enable_tx else '')+
                 f'hierarchy -top {top}; proc; opt; memory -nomap; '
                 f'opt; check -assert; write_json "{out}"')
        subprocess.run([args.yosys,"-Q","-T","-q","-p",command],cwd=ROOT,check=True)
        data=json.loads(out.read_text())
        if args.tx_snapshot:
            for module in data["modules"].values():
                assert not any(c["type"] in ("$dlatch","$adlatch") for c in module["cells"].values())
            print(check_rx_stage(data,top)+"; TX snapshot has no latches")
        elif args.enable_tx:
            for module in data["modules"].values():
                assert not any(c["type"] in ("$dlatch","$adlatch") for c in module["cells"].values())
            print(check_shape(data)+"; TX-enabled probe has no latches")
        elif args.tx_frontend:print(check_rx_frontend(data).replace("RX frontend","TX frontend"))
        else:print((check_rx_frontend if args.rx_frontend else check_rx_stage if args.rx_stage else check_shape)(data))

if __name__=="__main__":main()

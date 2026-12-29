#!/usr/bin/env python3
"""Compare optional managed source owner with existing actual tagged NIC."""
import argparse,tempfile
from pathlib import Path
from test_ne2000_tagged_mmio_structure import shape, TAG, GATE, TOP, FILES
OWNER="atlas_ne2000_service_authority"
MANAGED="atlas_ne2000_managed_mmio_frontend"
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--yosys",required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="atlas-ne-managed-shape-") as tmp:
        w=Path(tmp)
        tag=shape(a.yosys,TAG,(TAG,GATE,TOP,*FILES),w)
        managed=shape(a.yosys,MANAGED,(MANAGED,OWNER,TAG,GATE,TOP,*FILES),w)
        own=shape(a.yosys,OWNER,(OWNER,),w)
        assert managed[0]==tag[0],(managed,tag)
        assert sorted((size,width) for size,width,*_ in managed[0] if size>=1514)==[(1514,8),(1514,8),(8192,8),(8192,8)]
        assert not own[0]
        print("tagged memory/registers/cells:",tag)
        print("managed memory/registers/cells:",managed)
        print("standalone owner memory/registers/cells:",own)
        print("PASS generic managed NIC: all memory shapes identical; no latches, logic loops or undriven nets")
if __name__=="__main__":main()

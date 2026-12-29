#!/usr/bin/env python3
"""Compare optional coherent observation variant with actual managed NIC."""
import argparse,tempfile
from pathlib import Path
from test_ne2000_tagged_mmio_structure import shape,TAG,GATE,TOP,FILES
from test_ne2000_managed_mmio_structure import OWNER,MANAGED
VIEW="atlas_ne2000_authority_view";OBSERVED="atlas_ne2000_observed_mmio_frontend"
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--yosys",required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="atlas-ne-observed-shape-") as tmp:
        work=Path(tmp);base=(MANAGED,OWNER,TAG,GATE,TOP,*FILES)
        managed=shape(a.yosys,MANAGED,base,work)
        observed=shape(a.yosys,OBSERVED,(OBSERVED,VIEW,*base),work)
        view=shape(a.yosys,VIEW,(VIEW,),work)
        assert observed[0]==managed[0],(observed,managed)
        assert sorted((size,width) for size,width,*_ in observed[0] if size>=1514)==[(1514,8),(1514,8),(8192,8),(8192,8)]
        assert not view[0]
        print("managed memory/registers/cells:",managed)
        print("observed memory/registers/cells:",observed)
        print("standalone view memory/registers/cells:",view)
        print("PASS generic observed NIC: all memory shapes identical; no latches, logic loops or undriven nets")
if __name__=="__main__":main()

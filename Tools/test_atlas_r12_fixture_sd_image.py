#!/usr/bin/env python3
"""Reject ambiguous or qualified metadata before constructing any fixture."""
import copy
from atlas_r12_fixture_sd_image import check_receipts,PROFILE,SFP,DTB,STAGE
from atlas_r12_fixture_pins import KERNEL,KERNEL_SIZE,CONFIG

def main():
    k=dict(profile=PROFILE,operator_setup_qualified=False,physical_access_allowed=False,
           runtime_no_aperture_qualified=False,lw_effect_caller_present=True,
           zimage_sha256=KERNEL,zimage_size=KERNEL_SIZE,config_sha256=CONFIG)
    u=dict(profile=PROFILE,operator_setup_qualified=False,physical_access_allowed=False,
           kernel_sha256=KERNEL,stage_sha256=STAGE,sfp_size=SFP[0],
           sfp_sha256=SFP[1],dtb_sha256=DTB[1])
    check_receipts(k,u)
    cases=0
    for i,r in enumerate((k,u)):
        for key,value in r.items():
            for bad in ('invalid',None,not value) if isinstance(value,bool) else ('invalid',None):
                a,b=copy.deepcopy(k),copy.deepcopy(u)
                (a,b)[i][key]=bad
                try:check_receipts(a,b)
                except ValueError:cases+=1
                else:raise AssertionError((i,key,bad))
            a,b=copy.deepcopy(k),copy.deepcopy(u)
            del (a,b)[i][key]
            try:check_receipts(a,b)
            except ValueError:cases+=1
            else:raise AssertionError((i,key,'missing'))
    print(f'PASS {cases} fixture receipt mutations refused')
if __name__=='__main__':main()

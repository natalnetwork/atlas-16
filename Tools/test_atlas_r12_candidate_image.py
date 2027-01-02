#!/usr/bin/env python3
"""Only metadata validation, not a physical boot or image permission."""
import copy
from atlas_r12_candidate_sd_image import check_receipts,PROFILE,DTB
from atlas_r12_fixture_sd_image import SFP
def main():
 k=dict(profile=PROFILE,operator_setup_qualified=False,physical_access_allowed=False,runtime_no_aperture_qualified=False,
        lw_effect_caller_present=True,zimage_sha256='1'*64,zimage_size=7376424,config_sha256='2'*64,
        vmlinux_sha256='3'*64,challenge_header_sha256='4'*64,candidate_source_manifest_sha256='5'*64)
 u=dict(profile=PROFILE,operator_setup_qualified=False,physical_access_allowed=False,kernel_sha256='1'*64,
        dtb_sha256=DTB[1],sfp_sha256='6'*64,sfp_size=SFP[0],stage_sha256='7'*64,
        challenge_header_sha256='4'*64,candidate_kernel_source_manifest_sha256='5'*64,kernel_build_record_sha256='8'*64)
 check_receipts(k,u,'8'*64)
 n=0
 for i,r in enumerate((k,u)):
  for key,value in r.items():
   for bad in (None,not value) if isinstance(value,bool) else (None,'invalid'):
    a,b=copy.deepcopy(k),copy.deepcopy(u);(a,b)[i][key]=bad
    try:check_receipts(a,b,'8'*64)
    except ValueError:n+=1
    else:raise AssertionError((i,key,bad))
 try:check_receipts(k,u,'9'*64)
 except ValueError:n+=1
 else:raise AssertionError('kernel receipt binding')
 print('PASS',n,'candidate metadata corruptions refused')
if __name__=='__main__':main()

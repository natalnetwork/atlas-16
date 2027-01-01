#!/usr/bin/env python3
"""Use explicit profile checks for an alternate *regular file* SFP only."""
import sys,hashlib
from pathlib import Path
from atlas_r8_isolated_sd_image import verify_sfp
b=Path(sys.argv[1]).read_bytes();p=(len(b),hashlib.sha256(b).hexdigest())
def refuse(fn):
 try:fn()
 except ValueError:return
 raise AssertionError('incorrect profile admitted')
refuse(lambda:verify_sfp(b))
assert verify_sfp(b,p)['spl_copies']==4
refuse(lambda:verify_sfp(b,(len(b)+1,p[1])))
refuse(lambda:verify_sfp(b,(len(b),'0'*64)))
changed=bytearray(b);changed[-1]^=1;bad=bytes(changed)
refuse(lambda:verify_sfp(bad,(len(bad),hashlib.sha256(bad).hexdigest())))
print('PASS explicit alternate SFP pin and four refusals')
from atlas_r8_observer_boot_profile import compose_sfp
n=Path(sys.argv[2]).read_bytes();np=(len(n),hashlib.sha256(n).hexdigest())
combined=compose_sfp(b,n,np)
assert combined[:262144]==b[:262144] and combined[262144:]==n[262144:]
assert verify_sfp(combined,(len(combined),hashlib.sha256(combined).hexdigest()))['spl_copies']==4
refuse(lambda:compose_sfp(bad,n,np))
refuse(lambda:compose_sfp(b,n,(len(n),'0'*64)))
print('PASS unchanged R5 SPL and verified R6 main U-Boot, two refusals')

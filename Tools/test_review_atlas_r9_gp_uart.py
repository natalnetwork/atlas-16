#!/usr/bin/env python3
"""Synthetic GP extension to an actual R8 trace; does not claim a physical GP result."""
import sys
from pathlib import Path
from review_atlas_r9_gp_uart import review
from review_atlas_r8_first_config_uart import RESULT
r8=Path(sys.argv[1]).read_text()
assert not review(r8)['gp_isolated_observed']
# Explicit synthetic payload; real status flags not presumed.
group=''.join(f'[    2.800000] Atlas16 raw bridge reset id={i} reg=00000007 bit=1 api=0\n' for i in (97,96,98))
marker='[    2.900000] Atlas16 R9 GP isolated result=0 samples=3 flags=000001/000002/000003; no provider admission'
new=r8.replace(RESULT,RESULT+'\n'+group*47+marker)
r=review(new)
assert r['gp_isolated_observed'] and r['gp_bridge_snapshots']==47 and r['gp_flags']==[1,2,3]
assert not r['provider_qualified'] and not r['physical_access_allowed']
for changed in (new.replace(marker,marker.replace('samples=3','samples=2')),new.replace(marker,marker.replace('000001','800001')),new.replace(group*47,group*46),new.replace(group*47,group*47+group),new.replace(group*47,group.replace('reg=00000007','reg=00000006')+group*46),new.replace(marker,marker+'\n'+marker)):
    assert not review(changed)['gp_isolated_observed']
print('PASS synthetic GP success and 6 rejection mutations; actual R9 physical log still required')

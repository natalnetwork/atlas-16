#!/usr/bin/env python3
"""Replay the isolated first-configuration + GP transcript, not authority to open bridges."""
import argparse,json,re
from pathlib import Path
from review_atlas_r8_config_done_poll_uart import review as review_r8
from review_atlas_r8_first_config_uart import RESULT as FIRST
from review_atlas_r8_manager_uart import RESULT as MANAGER
from review_atlas_r8_observer_uart import RAW
from atlas_r9_gp_binding import GP_FLAGS
GP=re.compile(r'Atlas16 R9 GP isolated result=(-?\d+) samples=(\d+) flags=([0-9a-f]{6})/([0-9a-f]{6})/([0-9a-f]{6}); no provider admission')
def review(raw):
    if not isinstance(raw,str) or not 0<len(raw)<=2_000_000:raise ValueError('bounded UART text required')
    lines=raw.replace('\r\n','\n').replace('\r','\n').splitlines()
    plain=[re.sub(r'^\[\s*\d+\.\d+\]\s*','',l.strip()) for l in lines]
    first=[i for i,l in enumerate(plain) if l==FIRST];manager=[i for i,l in enumerate(plain) if l==MANAGER]
    gp=[i for i,l in enumerate(plain) if l.startswith('Atlas16 R9 GP isolated result=')]
    issues=[];removed=set();flags=[];safe_checks=0
    if len(first)!=1 or len(manager)!=1 or len(gp)!=1 or not first[0]<gp[0]<manager[0]:
        issues.append('missing, duplicate or out of order GP/first-config result')
    else:
        g=GP.fullmatch(plain[gp[0]])
        if not g or g[1]!='0' or g[2]!='3':issues.append('GP challenge result failed')
        else:
            flags=[int(x,16) for x in g.groups()[2:]]
            if any(x&~0x7fffff for x in flags):issues.append('GP flag outside defined 23-bit bus')
        pos=[i for i in range(first[0]+1,gp[0]) if plain[i].startswith('Atlas16 raw bridge reset ')]
        rows=[RAW.fullmatch(plain[i]) for i in pos];safe_checks=len(rows)//3
        # Minimum 47 safe callbacks; each additional poll adds 4, bounded 100 per request.
        if len(rows)%3 or not 47<=safe_checks<=1235 or (safe_checks-47)%4:
            issues.append('GP safe snapshot count not compatible with bounded protocol')
        if any(x is None for x in rows) or any(int(x[1])!=(97,96,98)[i%3] or int(x[2],16)&7!=7 or x.groups()[2:]!=('1','0') for i,x in enumerate(rows) if x):
            issues.append('GP bridge isolation mismatch')
        removed.update(pos+[gp[0]])
    base=review_r8('\n'.join(l for i,l in enumerate(lines) if i not in removed));issues+=base['issues']
    decoded=[{name:bool(word&(1<<i)) for i,name in enumerate(GP_FLAGS)} for word in flags]
    return dict(base,issues=issues,gp_isolated_observed=not issues,isolated_first_config_observed=not base['issues'],
                gp_bridge_snapshots=safe_checks,gp_flags=flags,gp_decoded=decoded,
                physical_access_allowed=False,provider_qualified=False,full_rc1_qualified=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('uart',type=Path);a=p.parse_args()
    if a.uart.is_symlink() or not a.uart.is_file() or a.uart.stat().st_size>2_000_000:raise ValueError('bounded regular UART required')
    print(json.dumps(review(a.uart.read_text(errors='replace')),sort_keys=True,indent=2))

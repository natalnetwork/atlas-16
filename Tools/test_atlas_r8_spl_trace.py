#!/usr/bin/env python3
"""Marker-only diff and strict attempt localization; no hardware execution."""
from atlas_r8_spl_trace import MARKS,marker,instrument_text,analyze
from pathlib import Path
import sys

def main():
    src=Path(sys.argv[1]);physical=Path(sys.argv[2]);checks=0
    for p,rows in MARKS.items():
        old=(src/p).read_text();new=instrument_text(old,p)
        for anchor,label,before in rows:
            assert new.count(marker(label))==1;new=new.replace(marker(label),'');checks+=1
        assert new==old;checks+=1
    actual=analyze(physical.read_text());assert actual['attempts']==4 and actual['last_observed_per_attempt']==[None]*4 and not actual['root_cause_proven'];checks+=1
    labels=sorted(label for rows in MARKS.values() for _,label,_ in rows);prefix='U-Boot SPL 2017.03\n'
    lines=['Atlas16 SPL TRACE '+l+'\n' for l in labels]
    for n in range(13):
        r=analyze(prefix+''.join(lines[:n]));assert r['trace_valid'] and r['last_observed_per_attempt']==([labels[n-1]] if n else [None]) and not r['physical_access_allowed'];checks+=1
    for bad in (lines[0],prefix+lines[1],prefix+lines[0]+lines[0],prefix+lines[0]+'Atlas16 SPL TRACE 02 WRONG\n'):
        assert not analyze(bad)['trace_valid'];checks+=1
    assert analyze(prefix+''.join(lines[:3])+prefix+''.join(lines[:2]))['last_observed_per_attempt']==[labels[2],labels[1]];checks+=1
    print(f'PASS {checks} trace/source checks, actual four-banner log localized only to before first marker')
if __name__=='__main__':main()

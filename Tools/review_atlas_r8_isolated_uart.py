#!/usr/bin/env python3
"""Read-only marker review for the R8 isolated diagnostic; not a release gate."""
import argparse,json,re
from pathlib import Path
START='Atlas16 R8 pinned isolation diagnostic; no command shell'
VERIFIED='Atlas16: pinned isolated Linux and disabled-provider DTB verified; no FPGA load'
KERNEL='Starting kernel ...'
INIT='Atlas16 isolation-only userspace; no device admission.'
READBACK=re.compile(r'^Atlas16 isolation readback: bridges=([0-9a-fA-F]{8}) ports=([0-9a-fA-F]{8}) handoff=([0-9a-fA-F]{8})/([0-9a-fA-F]{8})/([0-9a-fA-F]{8})$')
def review(raw):
    if not isinstance(raw,str) or not 0<len(raw)<=2_000_000:raise ValueError('bounded UART text required')
    lines=[l.strip() for l in raw.replace('\r\n','\n').replace('\r','\n').splitlines()]
    markers={n:[i for i,l in enumerate(lines) if l==n] for n in (START,VERIFIED,KERNEL,INIT)}
    spl=[i for i,l in enumerate(lines) if l.startswith('U-Boot SPL ')]
    observed=[]
    for i,l in enumerate(lines):
        m=READBACK.fullmatch(l)
        if m:
            b,p,h0,h1,h3=(int(x,16) for x in m.groups())
            observed.append(dict(line=i+1,bridges=b,ports=p,handoff=[h0,h1,h3],isolated=(b&7)==7 and (p&0x3fff)==0 and (h0,h1,h3)==(7,1,0x1ff)))
    issues=[]
    if any(len(v)!=1 for v in markers.values()) or len(spl)!=1:issues.append('missing, repeated or ambiguous boot markers')
    elif len(observed)!=2 or len([l for l in lines if l.startswith('Atlas16 isolation readback:')])!=2:issues.append('expected two exact register readbacks')
    else:
        ordered=[spl[0],markers[START][0],observed[0]['line']-1,observed[1]['line']-1,markers[VERIFIED][0],markers[KERNEL][0],markers[INIT][0]]
        if sorted(set(ordered))!=ordered:issues.append('unexpected boot sequence')
    if not all(x['isolated'] for x in observed):issues.append('unexpected bridge, SDRAM port or handoff readback')
    bad=re.compile(r'(kernel panic|not syncing|Atlas16 isolated boot stopped|reading\s+menu\.rbf|FPGA configuration failed|fpga load|watchdog reset)',re.I)
    unexpected=[i+1 for i,l in enumerate(lines) if bad.search(l) and l!=VERIFIED]
    if unexpected:issues.append('unexpected boot, reset, programming or failure line')
    return dict(status='uart_marker_review_only',expected_uart_sequence=not issues,issues=issues,unexpected_lines=unexpected,readbacks=observed,
                cold_power_proven=False,physical_access_allowed=False,provider_qualified=False,full_rc1_qualified=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('uart',type=Path);a=p.parse_args()
    if a.uart.is_symlink() or not a.uart.is_file() or a.uart.stat().st_size>2_000_000:raise ValueError('bounded regular UART log required')
    print(json.dumps(review(a.uart.read_text(errors='replace')),indent=2,sort_keys=True))

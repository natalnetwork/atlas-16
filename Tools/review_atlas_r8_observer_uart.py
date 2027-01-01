#!/usr/bin/env python3
"""Validate all four post-probe isolation register rows in an R8 UART log.
Register observations only, never evidence of provider or FPGA authorization.
"""
import argparse,json,re
from pathlib import Path
from review_atlas_r8_isolated_uart import review as review_boot,KERNEL,INIT
ROW=re.compile(r'Atlas16 isolated kernel bridge role=([1-4]) flags=([0-9a-f]{8}) reset=([01]) remap_mask=([0-9a-f]{8}) remap_shadow=([0-9a-f]{8}) handoff_probe=([0-9a-f]{8}) handoff_now=([0-9a-f]{8}) ports=([0-9a-f]{8})')
PREFIX='Atlas16 isolated kernel bridge '
RESULT='Atlas16 isolated kernel observation result=0 scope=2; no provider admission'
RAW=re.compile(r'Atlas16 raw bridge reset id=(96|97|98) reg=([0-9a-f]{8}) bit=([01]) api=([01])')
def review(raw,require_raw=False):
    base=review_boot(raw);lines=[re.sub(r'^\[\s*\d+\.\d+\]\s*','',l.strip()) for l in raw.replace('\r\n','\n').replace('\r','\n').splitlines()]
    positions=[];rows=[];issues=list(base['issues'])
    for i,l in enumerate(lines):
        if l.startswith(PREFIX):
            positions.append(i);m=ROW.fullmatch(l)
            if m:rows.append([int(v,16) for v in m.groups()])
    results=[i for i,l in enumerate(lines) if l.startswith('Atlas16 isolated kernel observation result=')]
    expected=[[1,1,1,0x10,0,0,0,0],[2,1,1,8,0,0,0,0],[3,1,1,0,0,0,0,0],[4,12,0,0,0,0x1ff,0x1ff,0]]
    if len(rows)!=4 or len(positions)!=4:issues.append('missing, ambiguous or malformed kernel bridge rows')
    else:
        for i,(r,e) in enumerate(zip(rows,expected)):
            validflags=(1,3) if i<2 else (e[1],)
            if r[1] not in validflags or r[:1]+r[2:]!=e[:1]+e[2:]:issues.append('nonisolated kernel row '+str(i+1))
    if len(results)!=1 or lines[results[0]]!=RESULT:issues.append('missing or failed observer result')
    elif base['expected_uart_sequence'] and len(positions)==4:
        order=[lines.index(KERNEL),*positions,results[0],lines.index(INIT)]
        if sorted(set(order))!=order:issues.append('unexpected post-probe observation order')
    if any(l.startswith('Atlas16 isolated kernel observer ') for l in lines):issues.append('observer start or timeout failure')
    raw_rows=[];raw_positions=[]
    if require_raw:
        for i,l in enumerate(lines):
            if l.startswith('Atlas16 raw bridge reset '):
                raw_positions.append(i);m=RAW.fullmatch(l)
                if m:
                    ident,reg,bit,api=m.groups();raw_rows.append((int(ident),int(reg,16),int(bit),int(api)))
        if len(raw_positions)!=6 or len(raw_rows)!=6 or [r[0] for r in raw_rows]!=[97,96,98]*2 or not all((r[1]&7)==7 and r[2:]==(1,0) for r in raw_rows):issues.append('missing or contradictory raw BRGMODRST samples')
        elif not positions or KERNEL not in lines or not (lines.index(KERNEL)<min(raw_positions)<max(raw_positions)<positions[0]):issues.append('unexpected raw reset sample order')
    return dict(base,status='kernel_uart_register_review_only',kernel_isolation_observed=not issues,issues=issues,kernel_rows=rows,raw_reset_samples=raw_rows,raw_reset_required=require_raw)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('uart',type=Path);p.add_argument('--require-raw',action='store_true');a=p.parse_args()
    if a.uart.is_symlink() or not a.uart.is_file() or not 0<a.uart.stat().st_size<=2_000_000:raise ValueError('bounded regular UART log required')
    print(json.dumps(review(a.uart.read_text(errors='replace'),a.require_raw),indent=2,sort_keys=True))

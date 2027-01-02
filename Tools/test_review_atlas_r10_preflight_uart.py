#!/usr/bin/env python3
"""Synthetic R10 evidence wrapped around a supplied R9 GP UART fixture."""
import argparse,re
from pathlib import Path
from review_atlas_r10_preflight_uart import review
from review_atlas_r8_isolated_uart import START,VERIFIED,READBACK
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('r9_uart',type=Path);a=p.parse_args()
    raw=a.r9_uart.read_text().replace('\r\n','\n').replace('\r','\n')
    readbacks=[ln for ln in raw.splitlines() if READBACK.fullmatch(ln.strip())];assert len(readbacks)==2
    r0='Atlas16 R10 final reset per=1000001f per2=000000ff bridge=00000007 ports=00000000'
    r1=r0.replace('1000001f','1040001f')
    m0='Atlas16 R10 final MMC ctrl=02000000 status=00000004 idsts=00000000 cmd=00000000 bmod=00000082'
    m1=m0.replace('00000082','00000002')
    m2=m1.replace('02000000','00000000')
    d0='Atlas16 R10 final MMC disable reg=1 old=00000082 new=00000002'
    d1='Atlas16 R10 final MMC disable reg=2 old=02000000 new=00000000'
    effect='Atlas16 R10 final SDMMC reset 1000001f -> 1040001f'
    result='Atlas16 R10 final boot isolation result=0; no FPGA bridge release'
    before='Atlas16 R10 read-only reset before-config a=00000001/00000000/1040001f/000000ff/00000007 b=00000001/00000000/1040001f/000000ff/00000007'
    after=before.replace('before-config','after-config')
    middle='\n'.join([r0,r0,m0,m0,d0,m1,m1,d1,m2,m2,r0,r0,effect,r1,r1,result,readbacks[1]])
    raw=raw.replace(START,'Atlas16 R10 isolated reset preflight; no command shell',1).replace(VERIFIED,middle+'\nAtlas16 R10: pinned Linux/DTB verified; SDMMC isolated; no FPGA load',1)
    # These insertions are synthetic and are never used as physical evidence.
    lines=raw.splitlines();idx=next(i for i,l in enumerate(lines) if 'Atlas16 isolated manager sample1' in l)
    # reset observer runs before manager readbacks, so insert before the
    # first subsequent manager observation's initial raw reset rows.
    bridge_rows=[i for i,l in enumerate(lines) if 'Atlas16 isolated kernel bridge role=' in l];assert len(bridge_rows)==4
    lines.insert(bridge_rows[-1]+1,before)
    idx=next(i for i,l in enumerate(lines) if 'Atlas16 isolated manager observation result=0' in l)
    lines.insert(idx+1,after);fixture='\n'.join(lines)
    r=review(fixture);assert r['r10_preflight_observed'],r['issues']
    cases=[
        ('before wrong order',fixture.replace(before,'',1).replace(after,after+'\n'+before,1)),
        ('lost reset',fixture.replace('per=1040001f','per=1000001f',1)),
        ('wrong disable',fixture.replace(d1,d1.replace('00000000','00000001'))),
        ('changed status',fixture.replace(m0,m0.replace('status=00000004','status=00000204'),1)),
        ('duplicated reset',fixture.replace(effect,effect+'\n'+effect,1)),
        ('wrong kernel reset',fixture.replace(after,after.replace('1040001f','1000001f'))),
        ('missing third isolation',fixture.replace(result+'\n'+readbacks[1],result,1)),
        ('wrong GP flags',fixture.replace('0006fb/0006fb/0006fb','0006fa/0006fb/0006fb',1)),
        ('boot failed',fixture.replace(result,result.replace('result=0','result=-7'),1)),
    ]
    for label,x in cases:assert x!=fixture and not review(x)['r10_preflight_observed'],label
    enabled_mid='\n'.join([m0,m0,d0,m1,m1,d1,m2,m2])
    disabled_fixture=fixture.replace(enabled_mid,m2+'\n'+m2,1)
    rd=review(disabled_fixture)
    assert rd['r10_preflight_observed'] and not rd['mmc_dma_was_enabled'],rd['issues']
    print('PASS synthetic R10 enabled/disabled-DMA transcripts and',len(cases),'corruptions refused; no physical result')
if __name__=='__main__':main()

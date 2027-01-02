#!/usr/bin/env python3
"""Strict R10 preflight transcript review; no authority/physical origin claim."""
import argparse,json,re
from pathlib import Path
from review_atlas_r9_gp_uart import review as gp_review,GP
from review_atlas_r8_isolated_uart import START,VERIFIED,READBACK
from review_atlas_r8_observer_uart import RESULT as OBS_RESULT,PREFIX as BRIDGE_ROW
from review_atlas_r8_manager_uart import RESULT as MANAGER_RESULT,M
NEW_START='Atlas16 R10 isolated reset preflight; no command shell'
NEW_VERIFIED='Atlas16 R10: pinned Linux/DTB verified; SDMMC isolated; no FPGA load'
RESULT='Atlas16 R10 final boot isolation result=0; no FPGA bridge release'
HEX='([0-9a-f]{8})'
RESET=re.compile('Atlas16 R10 final reset per='+HEX+' per2='+HEX+' bridge='+HEX+' ports='+HEX)
MMC=re.compile('Atlas16 R10 final MMC ctrl='+HEX+' status='+HEX+' idsts='+HEX+' cmd='+HEX+' bmod='+HEX)
DISABLE=re.compile('Atlas16 R10 final MMC disable reg=([12]) old='+HEX+' new='+HEX)
EFFECT=re.compile('Atlas16 R10 final SDMMC reset '+HEX+' -> '+HEX)
KRESET=re.compile('Atlas16 R10 read-only reset (before-config|after-config) a='+('/'.join([HEX]*5))+' b='+('/'.join([HEX]*5)))
SD=1<<22;MASTERS=0x1040001f;LIVE=0x20010140
def valid_reset(v,sd):
    p,p2,b,ports=v
    return p&(MASTERS&~SD)==MASTERS&~SD and bool(p&SD)==sd and p&LIVE==0 and p2&255==255 and b==7 and ports==0
def mmc_idle(v,enabled):
    ctrl,status,ids,cmd,bmod=v
    return not (status&(0x3ffe0000|0x6f8)) and bool(status&4) and not(ids&(0x1fe00|32|16|4)) and not(ctrl&(7|32|0xfc0)) and not(cmd&((1<<31)|0x0f000000)) and not(bmod&1) and bool(ctrl&(1<<25))==bool(bmod&128)==enabled
def review(raw,*,base_review=gp_review,expect_gp=True):
    if not isinstance(raw,str) or not 0<len(raw)<=2_000_000:raise ValueError('bounded UART required')
    lines=raw.replace('\r\n','\n').replace('\r','\n').splitlines()
    plain=[re.sub(r'^\[\s*\d+\.\d+\]\s*','',l.strip()) for l in lines]
    issues=[];events=[];removed=set();krows=[];readbacks=[]
    for i,l in enumerate(plain):
        rb=READBACK.fullmatch(l)
        if rb:readbacks.append((i,tuple(int(v,16) for v in rb.groups())))
        if l.startswith('Atlas16 R10 final ') or l.startswith('Atlas16 R10 read-only reset '):
            removed.add(i);matched=False
            for name,pattern in (('r',RESET),('m',MMC),('d',DISABLE),('e',EFFECT),('k',KRESET)):
                g=pattern.fullmatch(l)
                if not g:continue
                matched=True;vals=g.groups()
                if name=='k':krows.append((i,vals[0],tuple(int(v,16) for v in vals[1:])))
                else:events.append((i,name,tuple(int(v,16) for v in vals)))
                break
            if not matched:
                if l==RESULT:events.append((i,'ok',()))
                else:issues.append('malformed or failed R10 event')
    # Exactly two legal, complete callback sequences, including no-op
    # DMA-disabled path; no partial or duplicate sequence is admitted.
    kinds=''.join(x[1] for x in events)
    enabled=kinds=='rrmmdmmdmmrrerrok'
    disabled=kinds=='rrmmrrerrok'
    if not (enabled or disabled):issues.append('wrong R10 final reset/MMC event order')
    else:
        rs=[v for _,k,v in events if k=='r'];ms=[v for _,k,v in events if k=='m']
        ds=[v for _,k,v in events if k=='d'];effects=[v for _,k,v in events if k=='e']
        expected=(rs[0][0]|SD,*rs[0][1:])
        if rs[:4]!=[rs[0]]*4 or not valid_reset(rs[0],False) or rs[4:]!=[expected]*2 or not valid_reset(expected,True) or effects!=[(rs[0][0],expected[0])]:issues.append('wrong pre/post SD reset witnesses')
        if enabled:
            a=ms[0];b=(*a[:4],a[4]&~128);c=(a[0]&~(1<<25),*b[1:])
            if not mmc_idle(a,True) or ms!=[a,a,b,b,c,c] or not mmc_idle(c,False) or ds!=[(1,a[4],b[4]),(2,a[0],c[0])]:issues.append('wrong final MMC DMA clear witnesses')
        elif ms!=[ms[0]]*2 or not mmc_idle(ms[0],False) or ds:issues.append('not a stable already-disabled MMC')
    start=[i for i,l in enumerate(plain) if l==NEW_START];verified=[i for i,l in enumerate(plain) if l==NEW_VERIFIED]
    if len(readbacks)!=3 or len(start)!=1 or len(verified)!=1 or len([l for l in plain if l.startswith('Atlas16 isolation readback:')])!=3 or not events:
        issues.append('missing exact R10 boot markers/readback')
    elif not(start[0]<readbacks[0][0]<readbacks[1][0]<events[0][0]<events[-1][0]<readbacks[2][0]<verified[0]) or not all(v==(7,0,7,1,0x1ff) for _,v in readbacks):
        issues.append('unexpected R10 isolation order or raw registers')
    else:removed.add(readbacks[2][0])
    kexpected=[]
    if len(krows)!=2 or [x[1] for x in krows]!=['before-config','after-config']:
        issues.append('missing or ambiguous R10 kernel reset witnesses')
    else:
        for _,phase,v in krows:
            a,b=v[:5],v[5:]
            if a!=b or not valid_reset((a[2],a[3],a[4],0),True):issues.append('kernel peripheral reset mismatch '+phase)
            kexpected.append(a)
        br=[i for i,l in enumerate(plain) if l.startswith(BRIDGE_ROW)]
        manager=[i for i,l in enumerate(plain) if M.fullmatch(l)]
        mr=[i for i,l in enumerate(plain) if l==MANAGER_RESULT]
        obs=[i for i,l in enumerate(plain) if l==OBS_RESULT]
        if len(br)!=4 or len(manager)!=1 or len(mr)!=1 or len(obs)!=1 or not(br[-1]<krows[0][0]<manager[0]<mr[0]<krows[1][0]<obs[0]):issues.append('unexpected kernel reset observation order')
    normalized=[]
    for i,l in enumerate(lines):
        if i in removed:continue
        normalized.append(START if plain[i]==NEW_START else VERIFIED if plain[i]==NEW_VERIFIED else l)
    base=base_review('\n'.join(normalized));issues+=base['issues']
    if expect_gp and base.get('gp_flags')!=[0x6fb]*3:issues.append('not exact R9 held GP profile')
    return dict(base,issues=issues,r10_preflight_observed=not issues,
                mmc_dma_was_enabled=enabled,final_reset_samples=[v for _,k,v in events if k=='r'],
                kernel_reset_samples=kexpected,physical_origin_proven=False,
                lw_effect_caller_present=False,fpga_bridge_release_allowed=False,
                physical_access_allowed=False,provider_qualified=False,full_rc1_qualified=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('uart',type=Path);a=p.parse_args()
    if a.uart.is_symlink() or not a.uart.is_file() or not 0<a.uart.stat().st_size<=2_000_000:raise ValueError('bounded UART required')
    print(json.dumps(review(a.uart.read_text(errors='replace')),sort_keys=True,indent=2))

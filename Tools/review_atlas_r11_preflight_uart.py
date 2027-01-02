#!/usr/bin/env python3
"""Strict R11 CPU1-reset witness, independently retain R10 reset/GP checks."""
import argparse,json,re
from pathlib import Path
from review_atlas_r10_preflight_uart import review as r10_review,NEW_START,NEW_VERIFIED,KRESET
from review_atlas_r8_isolated_uart import READBACK
SPL=re.compile(r'Atlas16 R11 SPL CPU1 reset=([0-9a-f]{8})/([0-9a-f]{8}) status=([0-9a-f]{8})')
UB=re.compile(r'Atlas16 R11 U-Boot CPU1 reset=([0-9a-f]{8})/([0-9a-f]{8}) status=([0-9a-f]{8})')
S='Atlas16 R11 isolated CPU1-reset preflight; no command shell'
V='Atlas16 R11: pinned Linux/DTB verified; SDMMC isolated; no FPGA load'
def review(raw,*,r10_review_fn=r10_review):
 if not isinstance(raw,str) or not 0<len(raw)<=2_000_000:raise ValueError('bounded UART required')
 lines=raw.replace('\r\n','\n').replace('\r','\n').splitlines()
 plain=[re.sub(r'^\[\s*\d+\.\d+\]\s*','',l.strip()) for l in lines]
 problems=[];spl=[];ub=[];kr=[];rb=[];normalized=[]
 for i,l in enumerate(plain):
  if l==S:normalized.append(NEW_START);continue
  if l==V:normalized.append(NEW_VERIFIED);continue
  if READBACK.fullmatch(l):rb.append(i)
  if l.startswith('Atlas16 R11 SPL CPU1') or l.startswith('Atlas16 R11 U-Boot CPU1'):
   m=(SPL if l.startswith('Atlas16 R11 SPL') else UB).fullmatch(l)
   if not m:problems.append('malformed CPU1 readback');continue
   vals=tuple(int(v,16) for v in m.groups())
   if vals[:2]!=(2,2):problems.append('CPU1 not held in reset')
   (spl if l.startswith('Atlas16 R11 SPL') else ub).append((i,vals));continue
  if l.startswith('Atlas16 R11 read-only reset '):
   canonical=l.replace('Atlas16 R11 ','Atlas16 R10 ',1);m=KRESET.fullmatch(canonical)
   if not m:problems.append('malformed R11 kernel observation')
   else:
    vals=m.groups();a,b=tuple(int(v,16) for v in vals[1:6]),tuple(int(v,16) for v in vals[6:])
    if a[1]!=2 or b[1]!=2:problems.append('kernel CPU1 not held in reset')
    kr.append((i,vals[0],a,b))
   normalized.append(canonical);continue
  if l.startswith('Atlas16 R10 read-only reset ') or l in (NEW_START,NEW_VERIFIED):
   problems.append('mixed R10 and R11 identity')
  if re.search(r'(^CPU1:|Bringing up secondary CPUs|Brought up .* [2-9][0-9]* CPUs|Total of [2-9][0-9]* processors)',l):
   problems.append('secondary CPU startup evidence')
  normalized.append(lines[i])
 start=[i for i,l in enumerate(plain) if l==S];verified=[i for i,l in enumerate(plain) if l==V]
 if len(spl)!=1 or len(ub)!=3 or len(kr)!=2 or len(rb)!=3 or len(start)!=1 or len(verified)!=1:
  problems.append('missing or ambiguous R11 CPU1 witnesses')
 else:
  if not spl[0][0]<start[0]<ub[0][0]<rb[0]<ub[1][0]<rb[1]<ub[2][0]<rb[2]<verified[0]<kr[0][0]<kr[1][0]:
   problems.append('wrong R11 witness order')
 base=r10_review_fn('\n'.join(normalized))
 problems+=base['issues']
 return dict(base,issues=problems,r10_preflight_observed=False,r11_cpu1_reset_observed=not problems,
   spl_cpu1_rows=spl,uboot_cpu1_rows=ub,kernel_cpu1_rows=kr,
   physical_origin_proven=False,alternate_master_proven=False,runtime_no_aperture_qualified=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('uart',type=Path);a=p.parse_args()
 if a.uart.is_symlink() or not a.uart.is_file() or not 0<a.uart.stat().st_size<=2_000_000:raise ValueError('bounded UART required')
 print(json.dumps(review(a.uart.read_text(errors='replace')),sort_keys=True,indent=2))

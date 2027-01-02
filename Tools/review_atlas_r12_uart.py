#!/usr/bin/env python3
"""Read-only evidence review of the one-shot R12 control-plane diagnostic.

The parser never issues an operator token, grants authority or touches
hardware; a complete transcript alone is not proof of physical origin.
"""
import argparse,json,re
from pathlib import Path
from review_atlas_r11_etr_uart import review as etr_review,ETR
from review_atlas_r11_preflight_uart import review as cpu1_review,S,V,UB
from review_atlas_r10_preflight_uart import review as r10_review
from review_atlas_r8_first_config_uart import review as first_review,RESULT as FIRST
from review_atlas_r8_manager_uart import RESULT as MANAGER
from review_atlas_r8_observer_uart import RAW
from review_atlas_r8_isolated_uart import READBACK,KERNEL,INIT
START='Atlas16 R12 supervised LW candidate; no command shell'
VERIFIED='Atlas16 R12: pinned Linux/DTB verified; SDMMC isolated; operator receipt recorded; no FPGA load'
PROMPT='Atlas16 R12 supervised cold/no-DAP operator challenge; awaiting one token, 60s limit'
RECEIPT='Atlas16 R12 operator receipt recorded in RAM; no FPGA load or bridge release'
OPEN='Atlas16 LW control effect open rc=0; no aperture access'
CLOSE='Atlas16 LW control effect close rc=0; no aperture access'
RESULT=re.compile(r'Atlas16 R12 controlled LW result=0 complete=1 scope=2 observations=([0-9]+); no provider admission')
APERTURE=re.compile(r'Atlas16 R12 aperture (before-config|after-config) rc=0 sections=([0-9]+) pages=([0-9]+); no fabric access')
ONESHOT_ETR=re.compile(ETR.pattern.replace('(before-config|after-config)','(one-shot)'))
def valid_etr(line):
 m=ONESHOT_ETR.fullmatch(line)
 if not m or m[2]!='0':return False
 v=list(int(x,16) for x in m.groups()[2:])
 clk,mpu,misc,cida,cidb,dev,xid,cap,sts=v[:2],v[2:4],v[4:6],v[6:10],v[10:14],v[14:16],v[16:18],v[18:20],v[20:22]
 return (all(x[0]==x[1] for x in (clk,mpu,misc,dev,xid,cap,sts)) and
         clk[0]&0x30==0x30 and mpu[0]==2 and not misc[0]&0xe000 and
         cida==cidb==[0xd,0x90,5,0xb1] and dev[0]&0xc0==0x40 and
         xid[0]==cap[0]==0 and sts[0]&0x2c==0xc)
def expected_raw(reg):
 return [(str(n),f'{reg:08x}',str(int(bool(reg&(1<<(n-96))))),str(int(not(reg&(1<<(n-96)))))) for n in (97,96,98)]
def one_phase(lines,lo,hi,reg,minimum,prior_collect=False):
 rows=[];etr=[];issues=[]
 for i in range(lo,hi):
  l=lines[i]
  if l.startswith('Atlas16 raw bridge reset '):
   m=RAW.fullmatch(l)
   if not m:issues.append('malformed bridge row')
   else:rows.append(m.groups())
  elif l.startswith('Atlas16 R11 ETR one-shot'):
   if not valid_etr(l):issues.append('ETR not observed idle')
   preceding=[RAW.fullmatch(x) for x in lines[i-18:i]] if i-18>=lo else []
   if len(preceding)!=18 or any(x is None for x in preceding) or [x.groups() for x in preceding]!=expected_raw(reg)*6:issues.append('missing exact per-observation ETR guards')
   etr.append(i)
  elif l.startswith('Atlas16 '):issues.append('unexpected one-shot marker')
 count=len(etr);rawcount=21*count-(3 if prior_collect else 0)
 if count<minimum or count>minimum+(6 if minimum==98 else 3)*99*4 or (count-minimum)%4:issues.append('missing or invalid independent observation count')
 if len(rows)!=rawcount or rows!=expected_raw(reg)*(len(rows)//3):issues.append('bridge scope or exact observation row count mismatch')
 return issues,count,len(rows)
def review(raw):
 if not isinstance(raw,str) or not 0<len(raw)<=2_000_000:raise ValueError('bounded UART required')
 lines=[re.sub(r'^\[\s*\d+\.\d+\]\s*','',l.strip()) for l in raw.replace('\r\n','\n').replace('\r','\n').splitlines()]
 issues=[];remove=set();replace={};summary=[];reported=0
 bad=re.compile(r"kernel panic|not syncing|watchdog reset|FPGA configuration failed|reading\s+menu\.rbf|Atlas16 isolated boot stopped|\bOops:|\bBUG:|unhandled fault",re.I)
 if any(bad.search(l) for l in lines):issues.append('failure/reset marker anywhere in transcript')
 def one(marker):
  matches=[i for i,l in enumerate(lines) if l==marker]
  if len(matches)!=1:issues.append('missing or ambiguous '+marker);return None
  return matches[0]
 start,prompt,receipt,verified,kernel,init=[one(x) for x in (START,PROMPT,RECEIPT,VERIFIED,KERNEL,INIT)]
 first,opened,closed,manager=[one(x) for x in (FIRST,OPEN,CLOSE,MANAGER)]
 result=[i for i,l in enumerate(lines) if l.startswith('Atlas16 R12 controlled LW result=')]
 finish=result[0] if len(result)==1 else None
 if finish is None or not RESULT.fullmatch(lines[finish]):issues.append('missing or failed one-shot result')
 else:reported=int(RESULT.fullmatch(lines[finish])[1])
 if None not in (start,prompt,receipt,verified,kernel,first,opened,closed,finish,manager,init):
  order=[start,prompt,receipt,verified,kernel,first,opened,closed,finish,manager,init]
  if sorted(set(order))!=order:issues.append('wrong R12 marker order')
  else:
   for lo,hi,reg,minimum,initial in ((first+1,opened,7,51,True),(opened+1,closed,5,98,False),(closed+1,finish,7,49,False)):
    problems,count,nraw=one_phase(lines,lo,hi,reg,minimum,initial)
    issues.extend(problems);summary.append(dict(bridge_reset=reg,etr_count=count,raw_rows=nraw))
   if reported!=sum(r['etr_count'] for r in summary)-1:issues.append('reported independent observation count mismatch')
   if finish+1!=manager and any(l.startswith('Atlas16 ') for l in lines[finish+1:manager]):issues.append('unexpected post-effect marker')
   remove.update(range(first+1,finish+1))
   # R12 adds exactly one more U-Boot CPU1/reset witness after receipt.
   ubs=[(i,UB.fullmatch(l)) for i,l in enumerate(lines) if l.startswith('Atlas16 R11 U-Boot CPU1')]
   rbs=[(i,READBACK.fullmatch(l)) for i,l in enumerate(lines) if l.startswith('Atlas16 isolation readback:')]
   if len(ubs)!=4 or len(rbs)!=4 or any(m is None for _,m in ubs+rbs):
    issues.append('wrong R12 U-Boot witness count')
   elif not (rbs[2][0]<prompt<receipt<ubs[3][0]<rbs[3][0]<verified) or ubs[3][1].groups()[:2]!=('00000002','00000002') or tuple(int(v,16) for v in rbs[3][1].groups())!=(7,0,7,1,0x1ff):
    issues.append('invalid post-receipt isolation witness')
   else:remove.update((ubs[3][0],rbs[3][0]))
   remove.update((prompt,receipt));replace[start]=S;replace[verified]=V
 a=[]
 for i,l in enumerate(lines):
  if l.startswith('Atlas16 R12 aperture '):
   m=APERTURE.fullmatch(l)
   if not m or min(int(m[2]),int(m[3]))<=0:issues.append('invalid aperture-walk result')
   else:a.append((i,m[1],int(m[2]),int(m[3])))
   remove.add(i)
  if l.startswith('Atlas16 R12 ') and i not in remove and i not in replace:
   issues.append('unexpected or failed R12 marker')
 if len(a)!=2 or [v[1] for v in a]!=['before-config','after-config']:
  issues.append('missing aperture walk results')
 elif None not in (kernel,first,manager,init) and not kernel<a[0][0]<first<manager<a[1][0]<init:
  issues.append('wrong aperture walk order')
 # Reuse the exact existing R11 before/after ETR, CPU1 and R10 MMC
 # checks, but the base is passive first-config (not the old GP result).
 # No evidence is manufactured; only exact changed boot labels and
 # independently checked extra rows are normalized for the older parser.
 def r10_base(s):return r10_review(s,base_review=first_review,expect_gp=False)
 def cpu_base(s):return cpu1_review(s,r10_review_fn=r10_base)
 try:
  base=etr_review('\n'.join(replace.get(i,l) for i,l in enumerate(lines) if i not in remove),reset_review_fn=cpu_base)
  issues.extend(base['issues'])
 except ValueError as exc:
  base={};issues.append('base transcript invalid '+str(exc))
 return dict(base,issues=issues,one_shot_transcript_verified=not issues,observations=reported,
             one_shot_scopes=summary,aperture_walks=a,physical_origin_proven=False,
             runtime_no_aperture_qualified=False,physical_access_allowed=False,
             fpga_bridge_release_allowed=False,provider_qualified=False,full_rc1_qualified=False)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('uart',type=Path);a=p.parse_args()
 if a.uart.is_symlink() or not a.uart.is_file() or not 0<a.uart.stat().st_size<=2_000_000:raise ValueError('bounded UART required')
 print(json.dumps(review(a.uart.read_text(errors='replace')),sort_keys=True,indent=2))

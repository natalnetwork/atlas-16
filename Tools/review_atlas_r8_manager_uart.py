#!/usr/bin/env python3
"""Review passive manager and raw bridge observations; not programming permission."""
import argparse,json,re
from pathlib import Path
from review_atlas_r8_observer_uart import review as review_bridge,RAW,PREFIX
M=re.compile(r'Atlas16 isolated manager sample1 stat=([0-9a-f]{8}) ctl=([0-9a-f]{8}) mon=([0-9a-f]{8}); sample2 stat=([0-9a-f]{8}) ctl=([0-9a-f]{8}) mon=([0-9a-f]{8}); scope=([0-5]); no FPGA load')
RESULT='Atlas16 isolated manager observation result=0; no provider admission'
def classify(a,b):
 if a!=b:return 0
 stat,ctl,mon=a;mode=stat&7;msel=(stat>>3)&31
 if msel>=16 or msel&3==3 or mon&~0xfff:return 0
 if not mon&0x800:return 1
 if ctl&0x100 or mon&0x48:return 0
 if mode==0 and a==[0x50,0x200,0xb01]:return 5
 if mode in (1,2) and not mon&6:return mode+1
 if mode==4 and mon&7==7 and not ctl&1:return 4
 return 0

def review(raw):
 if not isinstance(raw,str) or not 0<len(raw)<=2_000_000:raise ValueError('bounded UART text required')
 lines=[l.strip() for l in raw.replace('\r\n','\n').replace('\r','\n').splitlines()];plain=[re.sub(r'^\[\s*\d+\.\d+\]\s*','',l) for l in lines]
 primary=[i for i,l in enumerate(plain) if l.startswith(PREFIX)]
 samples=[i for i,l in enumerate(plain) if l.startswith('Atlas16 isolated manager sample')]
 results=[i for i,l in enumerate(plain) if l.startswith('Atlas16 isolated manager observation result=')]
 resets=[i for i,l in enumerate(plain) if l.startswith('Atlas16 raw bridge reset ')]
 suspects=set();issue=[];data=[];scope=0
 if len(primary)!=4 or len(samples)!=1 or len(results)!=1 or len(resets)!=12:issue.append('wrong manager and bridge sample counts')
 else:
  extra=resets[6:];suspects.update(extra);suspects.update(samples);suspects.update(results)
  if not (primary[-1]<extra[0]<extra[-1]<samples[0]<results[0]):issue.append('unexpected manager measurement order')
  rr=[]
  for i in extra:
   p=RAW.fullmatch(plain[i])
   if p:rr.append((int(p[1]),int(p[2],16),int(p[3]),int(p[4])))
  if [r[0] for r in rr]!=[97,96,98]*2 or not all(r[1]&7==7 and r[2:]==(1,0) for r in rr):issue.append('manager witness bridge isolation mismatch')
  m=M.fullmatch(plain[samples[0]])
  if not m or plain[results[0]]!=RESULT:issue.append('manager observation failed or malformed')
  else:
   data=[int(v,16) for v in m.groups()[:6]];scope=classify(data[:3],data[3:]);
   if not scope or scope!=int(m[7]):issue.append('manager state mismatch')
  marker=[i for i,l in enumerate(plain) if l.startswith('Atlas16 isolated kernel observation result=')]
  if len(marker)!=1 or not results[0]<marker[0]:issue.append('manager observation must precede final kernel result')
 base=review_bridge('\n'.join(l for i,l in enumerate(lines) if i not in suspects),require_raw=True);issue+=base['issues']
 return dict(base,issues=issue,manager_samples=data,manager_scope=scope,manager_observation_verified=not issue,manager_cold_reset_observed=not issue and scope==2,manager_unconfigured_observed=not issue and scope in (2,3))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('uart',type=Path);a=p.parse_args()
 if a.uart.is_symlink() or not a.uart.is_file() or not 0<a.uart.stat().st_size<=2_000_000:raise ValueError('bounded regular UART required')
 print(json.dumps(review(a.uart.read_text(errors='replace')),indent=2,sort_keys=True))

#!/usr/bin/env python3
"""Review one-shot exact-RBF configuration while all bridges remain isolated.
No provider admission or full RC1 claim; a physical log never authorizes use.
"""
import argparse,json,re
from pathlib import Path
from review_atlas_r8_manager_uart import review as review_manager,M,RESULT as MANAGER_RESULT
from review_atlas_r8_observer_uart import RAW
G=re.compile(r'Atlas16 isolated first-config guard=([01]) stat=([0-9a-f]{8}) ctl=([0-9a-f]{8}) mon=([0-9a-f]{8}); all bridges isolated')
RESULT='Atlas16 isolated first-config result=0 checks=2 image_witness=1; no provider admission'
def review(raw):
 if not isinstance(raw,str) or not 0<len(raw)<=2_000_000:raise ValueError('bounded UART text required')
 lines=[l.strip() for l in raw.replace('\r\n','\n').replace('\r','\n').splitlines()];plain=[re.sub(r'^\[\s*\d+\.\d+\]\s*','',l) for l in lines]
 resets=[i for i,l in enumerate(plain) if l.startswith('Atlas16 raw bridge reset ')];g=[i for i,l in enumerate(plain) if l.startswith('Atlas16 isolated first-config guard=')];r=[i for i,l in enumerate(plain) if l.startswith('Atlas16 isolated first-config result=')];m=[i for i,l in enumerate(plain) if M.fullmatch(l)];mr=[i for i,l in enumerate(plain) if l==MANAGER_RESULT]
 issues=[];removed=set();guards=[]
 if len(resets)!=24 or len(g)!=2 or len(r)!=1 or len(m)!=1 or len(mr)!=1:issues.append('wrong first configuration marker counts')
 else:
  a,b=resets[12:18],resets[18:24];removed.update(a+b+g+r)
  if not (m[0]<a[0]<a[-1]<g[0]<b[0]<b[-1]<g[1]<r[0]<mr[0]):issues.append('unexpected first configuration sequence')
  for group in (a,b):
   rows=[RAW.fullmatch(plain[i]) for i in group]
   if any(x is None for x in rows) or [int(x[1]) for x in rows]!=[97,96,98]*2 or not all(int(x[2],16)&7==7 and x.groups()[2:] == ('1','0') for x in rows):issues.append('configuration bridge isolation mismatch')
  for i in g:
   v=G.fullmatch(plain[i]);
   if v:guards.append(tuple(int(t,16) for t in v.groups()))
  if len(guards)!=2 or guards[0]!=(0,0x50,0x200,0xb01) or guards[1][:3]!=(1,0x54,0x2c0) or guards[1][3]&~0x404!=0xb03:issues.append('configuration guard state mismatch')
  if plain[r[0]]!=RESULT:issues.append('configuration result or image witness missing')
 base=review_manager('\n'.join(l for i,l in enumerate(lines) if i not in removed));issues+=base['issues']
 if base['manager_scope']!=5:issues.append('first configuration did not begin in exact powered preconfiguration tuple')
 return dict(base,issues=issues,config_guard_samples=guards,isolated_first_config_observed=not issues,physical_access_allowed=False,provider_qualified=False,full_rc1_qualified=False)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('uart',type=Path);a=p.parse_args()
 if a.uart.is_symlink() or not a.uart.is_file() or not 0<a.uart.stat().st_size<=2_000_000:raise ValueError('bounded regular UART required')
 print(json.dumps(review(a.uart.read_text(errors='replace')),indent=2,sort_keys=True))

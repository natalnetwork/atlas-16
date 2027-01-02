#!/usr/bin/env python3
"""Synthetic R12 open/close transcript; deliberately not physical evidence."""
import argparse,re
from pathlib import Path
from review_atlas_r12_uart import review,START,VERIFIED,PROMPT,RECEIPT,OPEN,CLOSE,RESULT
from review_atlas_r11_preflight_uart import S,V,UB
from review_atlas_r8_isolated_uart import READBACK
from review_atlas_r8_first_config_uart import RESULT as FIRST
from review_atlas_r8_manager_uart import RESULT as MANAGER

def bridge(reg):
 return [f'Atlas16 raw bridge reset id={n} reg={reg:08x} bit={int(bool(reg&(1<<(n-96))))} api={int(not(reg&(1<<(n-96))))}' for n in (97,96,98)]
def synthetic(raw,extra=(0,0,0)):
 lines=[re.sub(r'^\[\s*\d+\.\d+\]\s*','',l.strip()) for l in raw.splitlines()]
 first=lines.index(FIRST);manager=lines.index(MANAGER)
 etr=next(l for l in lines if l.startswith('Atlas16 R11 ETR before-config'))
 row=etr.replace('before-config','one-shot')
 before=[l for l in lines[:first+1]]
 after=lines[manager:]
 pos=before.index(S);before[pos]=START
 pos=before.index(V)
 ub=[l for l in before[:pos] if UB.fullmatch(l)][-1]
 rb=[l for l in before[:pos] if READBACK.fullmatch(l)][-1]
 before[pos:pos+1]=[PROMPT,RECEIPT,ub,rb,VERIFIED]
 pos=before.index(etr);before.insert(pos+1,'Atlas16 R12 aperture before-config rc=0 sections=100 pages=512; no fabric access')
 aetr=next(l for l in after if l.startswith('Atlas16 R11 ETR after-config'))
 apos=after.index(aetr);after.insert(apos+1,'Atlas16 R12 aperture after-config rc=0 sections=100 pages=512; no fabric access')
 middle=[]
 for phase,(count,reg) in enumerate(((51+extra[0],7),(98+extra[1],5),(49+extra[2],7))):
  for i in range(count):
   middle+=bridge(reg)*6+[row]
   if phase or i:middle+=bridge(reg)
  if phase==0:middle.append(OPEN)
  if phase==1:middle.append(CLOSE)
 middle.append(f'Atlas16 R12 controlled LW result=0 complete=1 scope=2 observations={197+sum(extra)}; no provider admission')
 return '\n'.join(before+middle+after)

def main():
 p=argparse.ArgumentParser();p.add_argument('r11',type=Path);a=p.parse_args()
 raw=synthetic(a.r11.read_text(errors='replace'));r=review(raw)
 assert not r['issues'],r['issues']
 assert r['one_shot_transcript_verified'] and not r['physical_access_allowed']
 assert not review(synthetic(a.r11.read_text(errors='replace'),(4,8,4)))['issues']
 assert review(synthetic(a.r11.read_text(errors='replace'),(1,0,0)))['issues']
 for old,new in [(PROMPT,''),(START,START.replace('candidate','fixture')),(RECEIPT,''),(RECEIPT,RECEIPT+'\n'+RECEIPT),
                 (OPEN,CLOSE),(CLOSE,OPEN),(OPEN,OPEN.replace('rc=0','rc=-5')),
                 ('observations=197','observations=196'),('scope=2 observations','scope=3 observations'),
                 ('complete=1 scope','complete=0 scope'),
                 ('Atlas16 R12 aperture before-config rc=0','Atlas16 R12 aperture before-config rc=-5'),
                 ('sections=100 pages=512','sections=0 pages=512'),
                 ('Atlas16 R11 ETR one-shot rc=0','Atlas16 R11 ETR one-shot rc=-5'),
                 ('Atlas16 raw bridge reset id=97 reg=00000005 bit=0 api=1','Atlas16 raw bridge reset id=97 reg=00000007 bit=1 api=0'),
                 ('Atlas16 raw bridge reset id=96 reg=00000005 bit=1 api=0','Atlas16 raw bridge reset id=96 reg=00000004 bit=0 api=1'),
                 ('Atlas16 raw bridge reset id=97 reg=00000005 bit=0 api=1',''),
                 ('Atlas16 R11 ETR one-shot','Atlas16 R11 ETR after-config'),
                 (MANAGER,MANAGER+'\nAtlas16 R12 uncertain LW state; references retained; no reset/retry'),
                 (OPEN,OPEN+'\nKernel panic - not syncing: synthetic')]:
  assert old in raw
  assert review(raw.replace(old,new,1))['issues'],old
 print('PASS 19 synthetic corruptions rejected; transcript-only diagnosis')
if __name__=='__main__':main()

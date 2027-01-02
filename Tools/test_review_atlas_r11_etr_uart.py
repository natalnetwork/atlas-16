#!/usr/bin/env python3
"""Synthetic R11 ETR parser fixtures; no actual board evidence."""
import argparse
from pathlib import Path
from review_atlas_r11_etr_uart import review
def synthetic(raw):
 raw=raw.replace('Atlas16 SPL TRACE 01 CONSOLE READY','Atlas16 SPL TRACE 01 CONSOLE READY\nAtlas16 R11 SPL CPU1 reset=00000002/00000002 status=00000000')
 raw=raw.replace('Atlas16 isolation readback:', 'Atlas16 R11 U-Boot CPU1 reset=00000002/00000002 status=00000000\nAtlas16 isolation readback:')
 raw=raw.replace('Atlas16 R10 isolated reset preflight','Atlas16 R11 isolated CPU1-reset preflight').replace('Atlas16 R10: pinned Linux/DTB','Atlas16 R11: pinned Linux/DTB')
 raw=raw.replace('Atlas16 R10 read-only reset','Atlas16 R11 read-only reset').replace('00000000/00000000/1040001f','00000000/00000002/1040001f')
 lines=[]
 for l in raw.splitlines():
  if any(x in l for x in ('CPU1:', 'smp: Bringing up secondary CPUs','smp: Brought up 1 node, 2 CPUs','SMP: Total of 2 processors')):continue
  lines.append(l)
  if 'Atlas16 R11 read-only reset ' in l:
   phase='before-config' if 'before-config' in l else 'after-config'
   for ident in [97,96,98]*5:lines.append(f'Atlas16 raw bridge reset id={ident} reg=00000007 bit=1 api=0')
   lines.append('Atlas16 R11 ETR '+phase+' rc=0 clk=000003ff/000003ff mpu=00000002/00000002 misc=00000000/00000000 cid=0000000d/00000090/00000005/000000b1:0000000d/00000090/00000005/000000b1 id=00001240/00001240 xid=00000000/00000000 cap=00000000/00000000 sts=0000000c/0000000c; no bridge release')
 return '\n'.join(lines)
def main():
 p=argparse.ArgumentParser();p.add_argument('r10',type=Path);a=p.parse_args();raw=synthetic(a.r10.read_text(errors='replace'))
 r=review(raw);assert not r['issues'],r['issues'];assert r['r11_etr_idle_observed'] and not r['physical_access_allowed']
 for old,new in [('rc=0 clk=','rc=-5 clk='),('clk=000003ff/000003ff','clk=000003cf/000003cf'),
 ('mpu=00000002/00000002','mpu=00000000/00000000'),('misc=00000000/00000000','misc=00002000/00002000'),
 ('id=00001240/00001240','id=00001280/00001280'),('xid=00000000/00000000','xid=00000001/00000001'),
 ('cap=00000000/00000000','cap=00000001/00000001'),('sts=0000000c/0000000c','sts=0000002c/0000002c'),
 ('sts=0000000c/0000000c','sts=00000008/00000008'),('cid=0000000d','cid=00000000'),
 ('Atlas16 R11 ETR before-config','Atlas16 R11 ETR after-config'),
 ('Atlas16 raw bridge reset id=97 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=96 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=98 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=97 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=96 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=98 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=97 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=96 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=98 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=97 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=96 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=98 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=97 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=96 reg=00000007 bit=1 api=0\nAtlas16 raw bridge reset id=98 reg=00000007 bit=1 api=0\nAtlas16 R11 ETR before-config', 'Atlas16 R11 ETR before-config')]:
  assert old in raw
  assert review(raw.replace(old,new,1))['issues'],old
 print('PASS 12 rejected synthetic ETR UART corruptions, no physical-origin claim')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""R11 parser regression with synthetic derivative of exact R10 transcript."""
import argparse
from pathlib import Path
from review_atlas_r11_preflight_uart import review
def main():
 p=argparse.ArgumentParser();p.add_argument('r10',type=Path);a=p.parse_args()
 raw=a.r10.read_text(errors='replace')
 raw=raw.replace('Atlas16 SPL TRACE 01 CONSOLE READY','Atlas16 SPL TRACE 01 CONSOLE READY\nAtlas16 R11 SPL CPU1 reset=00000002/00000002 status=00000000')
 raw=raw.replace('Atlas16 isolation readback:', 'Atlas16 R11 U-Boot CPU1 reset=00000002/00000002 status=00000000\nAtlas16 isolation readback:')
 raw=raw.replace('Atlas16 R10 isolated reset preflight','Atlas16 R11 isolated CPU1-reset preflight')
 raw=raw.replace('Atlas16 R10: pinned Linux/DTB','Atlas16 R11: pinned Linux/DTB')
 raw=raw.replace('Atlas16 R10 read-only reset','Atlas16 R11 read-only reset')
 raw=raw.replace('00000000/00000000/1040001f','00000000/00000002/1040001f')
 raw='\n'.join(l for l in raw.splitlines() if not any(x in l for x in ('CPU1:', 'smp: Bringing up secondary CPUs','smp: Brought up 1 node, 2 CPUs','SMP: Total of 2 processors')))
 r=review(raw);assert not r['issues'],r['issues']
 assert r['r11_cpu1_reset_observed'] and not r['physical_access_allowed']
 for old,new in [('SPL CPU1 reset=00000002','SPL CPU1 reset=00000000'),
   ('U-Boot CPU1 reset=00000002/00000002','U-Boot CPU1 reset=00000002/00000000'),
   ('a=00000000/00000002','a=00000000/00000000'),('CPU1 reset=00000002/00000002','CPU1 reset=00000002/00000003'),
   ('Atlas16 R11 SPL CPU1','Atlas16 R10 SPL CPU1'),('Atlas16 R11 read-only reset','Atlas16 R10 read-only reset'),
   ('Atlas16 R11 U-Boot CPU1','Atlas16 R11 U-Boot WRONG'),
   ('Atlas16 SPL TRACE 01 CONSOLE READY','CPU1: online\nAtlas16 SPL TRACE 01 CONSOLE READY')]:
  assert old in raw,old
  assert review(raw.replace(old,new,1))['issues'],old
 print('PASS R11 synthetic UART fixture and eight rejected corruptions; no physical origin')
if __name__=='__main__':main()

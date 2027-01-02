#!/usr/bin/env python3
from pathlib import Path
import argparse
from stage_atlas_r11_etr import plan,OBS,RESET
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);a=p.parse_args()
 files,r=plan(a.source)
 s=files[OBS];assert s.count(b'atlas_r11_etr_observe(&owner,')==2
 assert b'atlas_lw_diag_kernel_once' not in s
 assert b'readl(d->membase + 16)' in files[RESET]
 assert not r['physical_access_allowed'] and not r['lw_effect_caller_present']
 adapter=next(v for k,v in files.items() if k.endswith('atlas_r11_etr_kernel.c'))
 assert b'writel(' not in adapter and b'readw(' not in adapter and b'ETR_BASE 0xff006000UL' in adapter
 assert b'precheck(owner,s)' in adapter and b'precheck(owner,&final)' in adapter
 print('PASS R11 ETR read-only source boundaries')
if __name__=='__main__':main()

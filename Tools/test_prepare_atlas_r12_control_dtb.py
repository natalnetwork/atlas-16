#!/usr/bin/env python3
import argparse
from pathlib import Path
from prepare_atlas_r12_control_dtb import plan,audit,stage
from prepare_atlas_protected_dtb import fdt_tree,string
def main():
 p=argparse.ArgumentParser()
 for n in ('parent','out','get','put'):p.add_argument(n,type=Path)
 a=p.parse_args();r=plan(fdt_tree(a.parent,str(a.get)));audit(r)
 for prop,v in [('atlas16,lw-control-diagnostic',string('r11-lw-control-only-v1')),
 ('atlas16,r12-boot-receipt',bytes([1])+bytes(31)),('atlas16,r12-boot-receipt',bytes(31))]:
  mut={k:dict(x) for k,x in r.items()};mut['/chosen'][prop]=v
  try:audit(mut)
  except ValueError:pass
  else:raise AssertionError('unsafe handoff placeholder accepted')
 rec=stage(*vars(a).values());assert not rec['physical_access_allowed']
 print('PASS empty R12 receipt, exact two-property delta and three mutations')
if __name__=='__main__':main()

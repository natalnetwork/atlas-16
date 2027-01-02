#!/usr/bin/env python3
"""Audit R11 DTB scope without opening any bridge."""
import argparse
from pathlib import Path
from prepare_atlas_protected_dtb import fdt_tree,string
from prepare_atlas_r11_no_aperture import expected,audit
def main():
 p=argparse.ArgumentParser();p.add_argument('r10',type=Path);p.add_argument('fdtget',type=Path);a=p.parse_args()
 base=fdt_tree(a.r10,str(a.fdtget));r=expected(base);rec=audit(r)
 assert rec['pmu_disabled'] and rec['cpu1_disabled'] and rec['lw_reg_overlap']==0 and not rec['physical_access_allowed']
 mutants=[]
 for name in ('/pmu@ff111000','/cpus/cpu@1','/atlas16-kio@ff240000'):
  m={k:dict(v) for k,v in r.items()};m[name]['status']=string('okay');mutants.append(m)
 m={k:dict(v) for k,v in r.items()};m['/soc/serial0@ffc02000']['reg']=bytes.fromhex('ff20000000001000');mutants.append(m)
 m={k:dict(v) for k,v in r.items()};m['/soc']['ranges']=bytes.fromhex('00000000ff20000000001000');mutants.append(m)
 m={k:dict(v) for k,v in r.items()};m['/soc/fpga_bridge@ff400000']['bridge-enable']=b'';mutants.append(m)
 for x in mutants:
  try:audit(x)
  except ValueError:pass
  else:raise AssertionError('allowed unsafe device-tree scope')
 print('PASS R11 DTB no-aperture inventory,',len(mutants),'mutations rejected')
if __name__=='__main__':main()

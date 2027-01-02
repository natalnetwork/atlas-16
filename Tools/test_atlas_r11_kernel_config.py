#!/usr/bin/env python3
"""Check the resolved R11 Kconfig, not just requested settings."""
import argparse
from pathlib import Path
from prepare_atlas_r11_kernel_config import audit, prepare, FORBIDDEN, REQUIRED
def main():
 p=argparse.ArgumentParser()
 for name in ('source','parent','cross','out'):p.add_argument(name,type=Path)
 a=p.parse_args()
 old=(a.parent/'.config').read_text()
 try:audit(old)
 except ValueError:pass
 else:raise AssertionError('R10 multi-CPU/perf config accepted')
 rec=prepare(a.source,a.parent,a.cross,a.out)
 new=(a.out/'.config').read_text()
 audit(new)
 assert rec['physical_access_allowed'] is False and rec['runtime_no_aperture_qualified'] is False
 n=0
 for k in FORBIDDEN:
  for val in ('y','m'):
   try:audit(new+'\nCONFIG_'+k+'='+val+'\n')
   except ValueError:n+=1
   else:raise AssertionError('enabled forbidden '+k)
 for k in REQUIRED:
  try:audit(new.replace('CONFIG_'+k+'=y','# CONFIG_'+k+' is not set'))
  except ValueError:n+=1
  else:raise AssertionError('missing required '+k)
 print('PASS resolved R11 config;',n,'mutations rejected')
if __name__=='__main__':main()

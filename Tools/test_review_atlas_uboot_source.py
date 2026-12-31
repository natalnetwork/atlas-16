#!/usr/bin/env python3
"""Check actual pinned upstream boot source without running it."""
import argparse,shutil,tempfile
from pathlib import Path
from review_atlas_uboot_source import review, SOURCES

def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);a=p.parse_args()
 r=review(a.source)
 assert r['upstream_handoff_mask']==0x3fff and r['atlas_generated_mask']==0x1ff
 assert r['upstream_spl_may_release_hps_bridges'] and r['upstream_spl_may_release_fpga_sdram']
 assert r['upstream_boot_loads_unpinned_fpga'] and r['upstream_env_can_override']
 assert r['upstream_bridge_disable_clears_bridge_reset']
 assert not r['physical_access_allowed'] and not r['running_bootloader_proven']
 count=0
 with tempfile.TemporaryDirectory() as td:
  root=Path(td)
  for f in SOURCES:
   target=root/f;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(a.source/f,target)
  for f in SOURCES:
   target=root/f;old=target.read_bytes();target.write_bytes(old+b'\n/* changed source */\n')
   try:review(root)
   except ValueError:count+=1
   else:raise AssertionError('accepted modified source '+f)
   target.write_bytes(old)
  target=root/next(iter(SOURCES));target.unlink()
  try:review(root)
  except (ValueError,OSError):count+=1
  else:raise AssertionError('accepted missing source')
 print(f'PASS pinned boot-source audit, {count} changed/missing artifacts rejected; no code executed')
if __name__=='__main__':main()

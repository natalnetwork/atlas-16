#!/usr/bin/env python3
import argparse
from pathlib import Path
from prepare_atlas_r11_uboot import plan
def main():
 p=argparse.ArgumentParser()
 for n in ('source','kernel_build','dtb'):p.add_argument(n,type=Path)
 p.add_argument('--etr',action='store_true');a=p.parse_args();files,rec=plan(*vars(a).values())
 spl=files['arch/arm/mach-socfpga/spl.c'].decode()
 main=files['common/main.c'].decode()
 assert spl.index('cpu1_first = readl')<spl.index('socfpga_per_reset_all();')
 assert 'cpu1_first != 2u' in spl and 'cpu1_second != cpu1_first' in spl
 assert 'mpu_a!=2u||mpu_b!=mpu_a' in main
 assert 'atlas_r10_uboot_prepare_launch(1,1)||atlas_observe(context)' in main
 assert 'no FPGA load' in main and not rec['physical_access_allowed']
 for name,data in files.items():
  assert data!=(a.source/name).read_bytes()
 print('PASS exact R11 pins and before/after CPU1 read-only gates')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Source-only cold boot isolation candidate; no board/media operations."""
import argparse,tempfile
from pathlib import Path
from prepare_atlas_isolated_uboot import prepare,validate

def main():
 p=argparse.ArgumentParser();p.add_argument('archive',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);dest=d/'candidate';result=prepare(a.archive,dest)
  assert result['status']=='isolation_only_uboot_source_candidate'
  assert result['boot_allowed'] is False and result['fpga_load_allowed'] is False
  assert result['physical_access_allowed'] is False and result['declared_handoff_mask']==0x1ff
  validate(dest)
  cases=[
   ('arch/arm/mach-socfpga/reset_manager.c','setbits_le32(&reset_manager_base->brg_mod_reset, 0x7);','clrbits_le32(&reset_manager_base->brg_mod_reset, 0x7);'),
   ('arch/arm/mach-socfpga/spl.c','socfpga_bridges_reset(1);','socfpga_bridges_reset(0);'),
   ('drivers/ddr/altera/sdram.c','sdram_write_verify(&sdr_ctrl->fpgaport_rst, 0);','sdram_write_verify(&sdr_ctrl->fpgaport_rst, cfg->fpgaport_rst);'),
   ('board/terasic/de10-nano/qts/sdram_config.h','0x1FF','0x3FFF'),
   ('arch/arm/mach-socfpga/misc.c','socfpga_bridges_reset(1);','socfpga_bridges_reset(0);'),
   ('include/configs/socfpga_de10_nano.h','#define CONFIG_ENV_IS_NOWHERE','#define CONFIG_ENV_IS_IN_MMC'),
   ('common/main.c','hang();','cli_loop();'),
   ('configs/Atlas16_isolation_defconfig','# CONFIG_CMD_FPGA is not set','CONFIG_CMD_FPGA=y'),
   ('configs/Atlas16_isolation_defconfig','# CONFIG_CMD_MEMORY is not set','CONFIG_CMD_MEMORY=y'),
  ]
  count=0
  for path,before,after in cases:
   f=dest/path;data=f.read_text();assert before in data,path;f.write_text(data.replace(before,after,1))
   try:validate(dest)
   except ValueError:count+=1
   else:raise AssertionError('accepted changed candidate '+path)
   f.write_text(data)
  validate(dest)
  try:prepare(a.archive,dest)
  except FileExistsError:count+=1
  else:raise AssertionError('overwrote prior candidate')
  bad=d/'bad.tar.gz';bad.write_bytes(b'wrong archive')
  try:prepare(bad,d/'bad-output')
  except ValueError:count+=1
  else:raise AssertionError('accepted other archive')
  assert not (d/'bad-output').exists()
  print(f'PASS source-only isolation candidate, {count} invalid inputs rejected; no code or media executed')
if __name__=='__main__':main()

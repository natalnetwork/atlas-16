#!/usr/bin/env python3
"""Read-only inspection of pinned upstream U-Boot source for Atlas16.
No code/configuration from that source is executed; no device access.
"""
import argparse,hashlib,json,re,sys
from pathlib import Path

REVISION='8dcc3484aac6f07314538e82530d446083085e12'
ARCHIVE_SHA256='d711a2f95721bd8d62390af8383b23e2ad5321635c9e7791948260acd7fb001c'
SOURCES={
 'arch/arm/mach-socfpga/reset_manager.c':'53bf41586f445a9f7436072230fbeba128007310d190058eecd5087aa32aed90',
 'arch/arm/mach-socfpga/spl.c':'e83fdc7db0720b9da396b49ef96ec682b4b9fa8b6bfc7cae3dccc66b3d13ba9f',
 'arch/arm/mach-socfpga/misc.c':'43565ad044972152173cbaea29b9a9e40d2da0526fb57a47d514c8e6fed3d367',
 'drivers/ddr/altera/sdram.c':'23d068cb0f42b664960529b0fcef200e26536081b17fbcac11b1fcba9784d390',
 'board/terasic/de10-nano/qts/sdram_config.h':'5c649ed9c0169b03c064c2070705638fd3de4776877c3ce71288a7c344cc11aa',
 'include/configs/socfpga_de10_nano.h':'618e3d40e839dad77dfd71f7cbbcf0acd4dac040e53238a6bc0ad7ec71a0c819',
 'configs/MiSTer_defconfig':'5b7caa6ae396d54777b9722ebb53b4d5cdce981c2ed78aa42bf98e87ff3087d6',
}


def require(ok,message):
 if not ok:raise ValueError(message)


def review(root):
 root=root.resolve(strict=True);data={}
 for f,sha in SOURCES.items():
  p=root/f;require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root) and p.stat().st_size<1_000_000,'unsafe/missing pinned source '+f)
  b=p.read_bytes();require(hashlib.sha256(b).hexdigest()==sha,'changed pinned source '+f);data[f]=b.decode('utf-8')
 reset,spl,misc,sdram,qts,env,config=data.values()
 m=re.findall(r'^#define\s+CONFIG_HPS_SDR_CTRLCFG_FPGAPORTRST\s+(0x[0-9A-Fa-f]+)$',qts,re.M)
 require(len(m)==1 and int(m[0],16)==0x3fff,'wrong upstream handoff source mask')
 require('socfpga_bridges_reset(0);' in spl and 'fpgamgr_test_fpga_ready()' in reset and
         'writel(0, &reset_manager_base->brg_mod_reset);' in reset,'unexpected SPL bridge reset site')
 require('sdram_mmr_init_full(0xffffffff)' in spl and
         'writel(cfg->fpgaport_rst, &sysmgr_regs->iswgrp_handoff[3]);' in sdram and
         re.search(r'if\s*\(fpgamgr_test_fpga_ready\(\)\)\s*\{\s*ret = sdram_write_verify\(&sdr_ctrl->fpgaport_rst,\s*cfg->fpgaport_rst\);',sdram),'unexpected SPL SDRAM release site')
 require('socfpga_bridges_reset(0);' in misc and 'writel(iswgrp_handoff[3], SOCFPGA_SDR_ADDRESS + 0x5080);' in misc,'unexpected U-Boot bridge control site')
 disable=misc.split("case 'd':",1)[1].split('default:',1)[0]
 require('writel(0, SOCFPGA_SDR_ADDRESS + 0x5080);' in disable and
         'writel(0, &reset_manager_base->brg_mod_reset);' in disable,'unexpected bridge disable behaviour')
 require('core=menu.rbf' in env and 'fpga load 0' in env and 'bridge enable' in env and
         'env import -t' in env and '#define CONFIG_ENV_IS_IN_MMC' in env and
         'run mmcload; run mmcboot' in env and 'CONFIG_CMD_FPGA=y' in config and 'CONFIG_CMD_MEMORY=y' in config,'unexpected boot/environment path')
 return {'status':'pinned_upstream_boot_source_audit_only','upstream_revision':REVISION,'archive_sha256':ARCHIVE_SHA256,
         'source_file_count':len(SOURCES),'upstream_handoff_mask':int(m[0],16),'atlas_generated_mask':0x1ff,
         'upstream_spl_may_release_hps_bridges':True,'upstream_spl_may_release_fpga_sdram':True,
         'upstream_boot_loads_unpinned_fpga':True,'upstream_env_can_override':True,
         'upstream_bridge_disable_clears_bridge_reset':True,'running_bootloader_proven':False,
         'cold_boot_isolation_proven':False,'physical_access_allowed':False,'code_executed':False}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args()
 try:print(json.dumps(review(a.source),indent=2,sort_keys=True))
 except (ValueError,OSError) as e:sys.exit('FAIL: '+str(e))

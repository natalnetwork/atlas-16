#!/usr/bin/env python3
"""Stage an isolated R10 SPL source candidate on exact R9 inputs.
This does not build a boot image, write media or touch any board."""
import argparse,hashlib,json
from pathlib import Path
SOURCE_PINS={
    'arch/arm/mach-socfpga/spl.c':'558e32876742c7ed995067f1739a43ae8f9e48a502e1415520976f9c32e9271a',
    'arch/arm/mach-socfpga/reset_manager.c':'5e3a94be17e924ae72f6491dc71511ec93662501452a6ee1b239bc9641545aa7',
    'arch/arm/mach-socfpga/misc.c':'49ff0f5c25731251e218f8b913a0d3498ff20f8690c11f38a80d6e3c81d6fe72',
    'drivers/mmc/dw_mmc.c':'5c1f0426bb8c25833214d40b72d3cd9fab7114bcb01acb699f8c4c7c1d63d65d',
    'include/dwmmc.h':'e3981f33c1423578e395a3a8f0406d11632b079ea704dac89c351b5de989659f',
}
CONFIG_PIN='3e1a32c7e9e05d088597c5aefae21d2c404ddc6d7b2fe25974bcf265ade4408f'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def exact(path,pin):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<1024*1024,'regular bounded source required')
    data=path.read_bytes();require(sha(data)==pin,'source pin mismatch: '+path.name);return data.decode('ascii')
def stage(source,config,out):
    require(not out.exists() and not out.is_symlink(),'new output directory required')
    code={name:exact(source/name,pin) for name,pin in SOURCE_PINS.items()}
    cfg=exact(config,CONFIG_PIN)
    for k in ('CONFIG_MMC=y','CONFIG_SPL_MMC_SUPPORT=y','CONFIG_MMC_DW_SOCFPGA=y',
              '# CONFIG_DMA is not set','# CONFIG_NET is not set','# CONFIG_USB is not set','# CONFIG_NAND_DENALI is not set'):
        require(k in cfg.splitlines(),'missing expected configuration: '+k)
    # External PL330 is not the DW MMC internal descriptor DMA. Keep the
    # former in reset from the existing early reset-all, rather than
    # release it and assume later Linux DTB disable proves inactivity.
    spl=code['arch/arm/mach-socfpga/spl.c']
    old=spl[spl.index('u32 spl_boot_device(void)'):spl.index('#ifdef CONFIG_SPL_MMC_SUPPORT')]
    require(old.count('SOCFPGA_RESET(DMA), 0')==1 and old.count('SOCFPGA_RESET(SDMMC), 0')==1,'unexpected boot device path')
    new='''u32 spl_boot_device(void)
{
	const u32 bsel = readl(&sysmgr_regs->bootinfo);
	/* R10 diagnostic: only the physically selected SD/MMC boot.
	 * DW MMC uses its own internal DMA, not the PL330 master. */
	switch (bsel & 0x7) {
	case 0x4:
	case 0x5:
		socfpga_per_reset(SOCFPGA_RESET(SDMMC), 0);
		return BOOT_DEVICE_MMC1;
	default:
		printf("Atlas16 R10: unsupported boot selection %08x\\n", bsel);
		hang();
	}
}

'''
    spl=spl.replace(old,new)
    reset=code['arch/arm/mach-socfpga/reset_manager.c']
    old='''void reset_deassert_peripherals_handoff(void)
{
	writel(0, &reset_manager_base->per_mod_reset);
}'''
    new='''void reset_deassert_peripherals_handoff(void)
{
	/* R10 isolated boot. Do not reassert an unexpectedly released
	 * master: stop instead. Keep EMAC0/1, USB0/1, NAND and PL330
	 * in their early reset-all state; SDMMC alone remains needed
	 * for the final pinned file reads. Preserve all DMAIF resets. */
	const u32 hold = 0x1000001f;
	if ((readl(&reset_manager_base->per_mod_reset) & hold) != hold ||
	    (readl(&reset_manager_base->per2_mod_reset) & 0xff) != 0xff)
		hang();
	writel(hold, &reset_manager_base->per_mod_reset);
	if (readl(&reset_manager_base->per_mod_reset) != hold ||
	    (readl(&reset_manager_base->per2_mod_reset) & 0xff) != 0xff)
		hang();
}'''
    require(reset.count(old)==1,'unexpected release-all path');reset=reset.replace(old,new)
    require('socfpga_per_reset_all();' in spl and 'reset_deassert_peripherals_handoff();' in spl,'reset precondition missing')
    files={'spl.c':spl.encode('ascii'),'reset_manager.c':reset.encode('ascii')}
    rec={'profile':'ATLAS16-R10-SPL-SOURCE-1','source_pins':SOURCE_PINS,'config_sha256':CONFIG_PIN,
         'held_non_mmc_master_mask':'0x1000001f','held_external_dma_interface_mask':'0x000000ff',
         'mmc_internal_dma_allowed_until_final_pin_checks':True,'outputs':{name:sha(raw) for name,raw in files.items()},
         'physical_access_allowed':False,'boot_image_built':False,'scope':'file-only source stage, no alternate-master physical proof'}
    out.mkdir()
    for name,raw in files.items():
        with (out/name).open('xb') as f:f.write(raw)
    with (out/'R10-SPL-ISOLATION.json').open('x',encoding='ascii') as f:json.dump(rec,f,indent=2,sort_keys=True);f.write('\n')
    return rec
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('config',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();print(json.dumps(stage(a.source,a.config,a.output),sort_keys=True,indent=2))

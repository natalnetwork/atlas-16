#!/usr/bin/env python3
"""Prepare a deliberately non-bootable isolated SPL/U-Boot source candidate.

The pinned archive is GPL upstream; preserve original license headers. No
build, flash, boot, generated code execution, or device operation here.
This deliberately stops at U-Boot rather than starting an unpinned OS.
"""
import argparse,hashlib,json,re,shutil,tarfile,tempfile
from pathlib import Path
from review_atlas_uboot_source import review,REVISION,ARCHIVE_SHA256,SOURCES,require

RESET='arch/arm/mach-socfpga/reset_manager.c'
SPL='arch/arm/mach-socfpga/spl.c'
MISC='arch/arm/mach-socfpga/misc.c'
SDR='drivers/ddr/altera/sdram.c'
QTS='board/terasic/de10-nano/qts/sdram_config.h'
HEADER='include/configs/socfpga_de10_nano.h'
MAIN='common/main.c'
DEFCONFIG='configs/Atlas16_isolation_defconfig'
PATCHED=(RESET,SPL,MISC,SDR,QTS,HEADER,MAIN,DEFCONFIG)
MAIN_SHA='a777b4a553bea33c9d75211f91605c68b044074eb2c0b3d0a827a3c6d8c4d7f2'
DISABLE=('CMD_FPGA','CMD_MEMORY','CMD_IMPORTENV','CMD_EXPORTENV','CMD_SAVEENV','CMD_SOURCE','CMD_GO','CMD_RUN',
         'CMD_BOOTD','CMD_LOADS','CMD_LOADB','CMD_UNZIP','CMD_EDITENV','CMD_ASKENV','CMD_GREPENV','CMD_EXT4_WRITE')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(text,before,after):
 require(text.count(before)==1,'missing or ambiguous pinned patch anchor')
 return text.replace(before,after,1)


def validate(root):
 def read(name):return (root/name).read_text()
 reset,spl,misc,sdr,qts,header,main,cfg=map(read,PATCHED)
 # Actual independent source constraints. No persisted manifest can turn
 # a changed release path into an admitted candidate.
 nonvirtual=reset.split('#else\n\n#define L3REGS_REMAP_LWHPS2FPGA_MASK',1)
 require(len(nonvirtual)==2,'missing dedicated reset implementation')
 rs=nonvirtual[1]
 require('setbits_le32(&reset_manager_base->brg_mod_reset, 0x7);' in rs and
         'writel(0x1, SOCFPGA_L3REGS_ADDRESS);' in rs and
         'writel(0x7, &sysmgr_regs->iswgrp_handoff[0]);' in rs and
         'writel(0x1, &sysmgr_regs->iswgrp_handoff[1]);' in rs and
         '(readl(&reset_manager_base->brg_mod_reset) & 0x7) != 0x7' in rs and
         'readl(&sysmgr_regs->iswgrp_handoff[0]) != 0x7' in rs and
         'readl(&sysmgr_regs->iswgrp_handoff[1]) != 0x1' in rs and 'hang();' in rs and
         'fpgamgr_test_fpga_ready' not in rs and 'writel(0, &reset_manager_base->brg_mod_reset)' not in rs and
         'clrbits_le32' not in rs,'unexpected HPS reset release path')
 require(spl.count('socfpga_bridges_reset(1);')==3 and 'socfpga_bridges_reset(0);' not in spl,'SPL releases bridge')
 require(misc.count('socfpga_bridges_reset(1);')==2 and 'socfpga_bridges_reset(0);' not in misc and
         'do_bridge(' not in misc and 'socfpga_sdram_apply_static_cfg(' not in misc and 'iswgrp_handoff[3]' not in misc,'U-Boot alternate bridge release path')
 body=sdr.split('int sdram_mmr_init_full(unsigned int sdr_phy_reg)',1)[1].split('unsigned long sdram_calculate_size(void)',1)[0]
 require(body.count('sdram_write_verify(&sdr_ctrl->fpgaport_rst, 0);')==2 and
         body.index('sdram_write_verify(&sdr_ctrl->fpgaport_rst, 0);')<body.index('sdr_load_regs(cfg);') and
         'fpgamgr_test_fpga_ready()' not in body and
         'cfg->fpgaport_rst != 0x1ff' in body and
         'readl(&sysmgr_regs->iswgrp_handoff[3]) != 0x1ff' in body and
         '(readl(&sdr_ctrl->fpgaport_rst) & 0x3fff) != 0' in body,'FPGA-to-SDRAM isolation or handoff unverified')
 require(re.findall(r'^#define\s+CONFIG_HPS_SDR_CTRLCFG_FPGAPORTRST\s+(\S+)$',qts,re.M)==['0x1FF'],'wrong generated mask declaration')
 require('#define CONFIG_ENV_IS_NOWHERE' in header and 'CONFIG_ENV_IS_IN_MMC' not in header and
         'menu.rbf' not in header and 'fpga load' not in header and 'bridge enable' not in header and
         'env import' not in header and 'run mmcload' not in header and 'CONFIG_BOOTCOMMAND\t"echo Atlas16 isolation-only"' in header,'mutable boot or FPGA path remains')
 require(re.search(r'void main_loop\(void\)\s*\{\s*puts\("Atlas16 isolation-only candidate; no OS boot or CLI\\n"\);\s*hang\(\);\s*\}\s*$',main) is not None and
         'autoboot_command(' not in main and 'cli_loop(' not in main,'candidate may execute OS boot or CLI')
 for name in DISABLE:
  require(f'# CONFIG_{name} is not set' in cfg and f'CONFIG_{name}=y' not in cfg,'alternate command enabled '+name)
 return True


def prepare(archive,destination):
 archive=archive.resolve(strict=True);destination=destination.absolute()
 if destination.exists():raise FileExistsError(destination)
 require(archive.is_file() and sha(archive)==ARCHIVE_SHA256,'wrong pinned U-Boot archive')
 destination.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='atlas-uboot-isolation-',dir=destination.parent) as tmp:
  d=Path(tmp)
  with tarfile.open(archive,'r:gz') as t:
   members=t.getmembers();require(len(members)<100000 and sum(x.size for x in members)<256*1024*1024,'oversized upstream source archive')
   t.extractall(d,filter='data')
  root=d/('u-boot_MiSTer-'+REVISION);review(root);require(sha(root/MAIN)==MAIN_SHA,'wrong pinned main loop')
  def get(n):return (root/n).read_text()
  def put(n,s):(root/n).write_text(s)
  # This is intentionally a separate source build, not a patch to the
  # user's current U-Boot image. The known three bridge reset bits are
  # asserted; L3 remap is write-only, recorded handoff is not readback.
  s=get(RESET);start=s.index('void socfpga_bridges_reset(int enable)',s.index('#define L3REGS_REMAP_LWHPS2FPGA_MASK'));end=s.index('\n#endif',start)
  s=s[:start]+'''void socfpga_bridges_reset(int enable)
{
	/* Atlas16 isolation-only build: never release the three bridges.
	 * This is register readback, not physical all-master drain proof. */
	(void)enable;
	setbits_le32(&reset_manager_base->brg_mod_reset, 0x7);
	writel(0x1, SOCFPGA_L3REGS_ADDRESS);
	writel(0x7, &sysmgr_regs->iswgrp_handoff[0]);
	writel(0x1, &sysmgr_regs->iswgrp_handoff[1]);
	if ((readl(&reset_manager_base->brg_mod_reset) & 0x7) != 0x7 ||
	    readl(&sysmgr_regs->iswgrp_handoff[0]) != 0x7 ||
	    readl(&sysmgr_regs->iswgrp_handoff[1]) != 0x1)
		hang();
}
'''+s[end:];put(RESET,s)
  put(SPL,replace_once(get(SPL),'socfpga_bridges_reset(0);','socfpga_bridges_reset(1);'))
  s=get(MISC);s=replace_once(s,'socfpga_bridges_reset(0);','socfpga_bridges_reset(1);');s=replace_once(s,'static uint32_t iswgrp_handoff[8];\n\n','');s=replace_once(s,'int arch_early_init_r(void)\n{\n\tint i;','int arch_early_init_r(void)\n{');s=replace_once(s,'\tfor (i = 0; i < 8; i++)\t/* Cache initial SW setting regs */\n\t\tiswgrp_handoff[i] = readl(&sysmgr_regs->iswgrp_handoff[i]);\n\n','');s=s[:s.index('static void socfpga_sdram_apply_static_cfg(void)')];put(MISC,s)
  s=get(SDR);a=s.index('int sdram_mmr_init_full(unsigned int sdr_phy_reg)');b=s.index('\n/**\n * sdram_calculate_size()',a);body=s[a:b]
  body=replace_once(body,'\tint ret;\n\n\twritel(rows,','''	int ret;

	/* Keep every FPGA-to-SDRAM port reset before loading controller
	 * parameters. The nine-port handoff declaration is not enable. */
	ret = sdram_write_verify(&sdr_ctrl->fpgaport_rst, 0);
	if (ret || cfg->fpgaport_rst != 0x1ff)
		return -EINVAL;

	writel(rows,''')
  start=body.index('\t/* saving this value to SYSMGR');end=body.index('\t/* Restore the SDR PHY Register',start)
  body=body[:start]+'''	/* Publish exactly the generated candidate usage mask, never
	 * release any port. Read back the live all-disabled word. */
	writel(cfg->fpgaport_rst, &sysmgr_regs->iswgrp_handoff[3]);
	ret = sdram_write_verify(&sdr_ctrl->fpgaport_rst, 0);
	if (ret || readl(&sysmgr_regs->iswgrp_handoff[3]) != 0x1ff)
		return -EINVAL;

'''+body[end:]
  body=replace_once(body,'\tsdram_dump_protection_config();\n\n\treturn 0;','''	sdram_dump_protection_config();

	if ((readl(&sdr_ctrl->fpgaport_rst) & 0x3fff) != 0 ||
	    readl(&sysmgr_regs->iswgrp_handoff[3]) != 0x1ff)
		return -EINVAL;
	return 0;''');put(SDR,s[:a]+body+s[b:])
  s=get(QTS);s=replace_once(s,'CONFIG_HPS_SDR_CTRLCFG_FPGAPORTRST\t\t\t0x3FFF','CONFIG_HPS_SDR_CTRLCFG_FPGAPORTRST\t\t\t0x1FF');put(QTS,s)
  s=get(HEADER);s=re.sub(r'^#define CONFIG_BOOTCOMMAND[^\n]*', '#define CONFIG_BOOTCOMMAND\t"echo Atlas16 isolation-only"',s,count=1,flags=re.M);s=replace_once(s,'#define CONFIG_ENV_IS_IN_MMC','#define CONFIG_ENV_IS_NOWHERE');a=s.index('/* Extra Environment */');b=s.index('/* The rest of the configuration',a);s=s[:a]+'/* No mutable external boot environment in isolation-only build. */\n'+s[b:];put(HEADER,s)
  s=get(MAIN);s=s[:s.index('static void run_preboot_environment_command(void)')]+'''/* Deliberately non-bootable Atlas16 isolation-only build. */
void main_loop(void)
{
	puts("Atlas16 isolation-only candidate; no OS boot or CLI\\n");
	hang();
}
''';put(MAIN,s)
  cfg=get('configs/MiSTer_defconfig')
  for name in DISABLE:cfg=replace_once(cfg,f'CONFIG_{name}=y',f'# CONFIG_{name} is not set')
  put(DEFCONFIG,cfg);validate(root)
  manifest={'status':'isolation_only_uboot_source_candidate','upstream_revision':REVISION,'archive_sha256':ARCHIVE_SHA256,
   'declared_handoff_mask':0x1ff,'live_all_port_reset_not_expected':0,'physical_access_allowed':False,'boot_allowed':False,
   'fpga_load_allowed':False,'full_generated_qts_validated':False,'cold_boot_isolation_proven':False,
   'patched_sha256':{f:sha(root/f) for f in PATCHED}}
  (root/'atlas-isolation-source.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
  shutil.move(root,destination)
 return manifest

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('destination',type=Path);a=p.parse_args()
 print(json.dumps(prepare(a.archive,a.destination),indent=2,sort_keys=True))

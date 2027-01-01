#!/usr/bin/env python3
"""Source-only narrow helper for hard manager GP registers; no caller or hardware access."""
import argparse,hashlib
from pathlib import Path
OLD_PIN='9a98df367f87dae914810a1e6de7d9aca30f3dd0ce2a75da7bb0ec030f082ac6'
ANCHOR=b'static int socfpga_fpga_probe(struct platform_device *pdev)'
HELPER=b'''#ifdef CONFIG_ATLAS16_ISOLATED_GP_OBSERVER
/* Cyclone V HPS TRM Fabric I/O, hard FPGA-manager register slave;
 * not the fabric AXI aperture. Separate opt-in R9 diagnostic only.
 * The caller retains exact image and isolated bridge ownership. */
#define ATLAS_FPGAMGR_GPO 0x10u
#define ATLAS_FPGAMGR_GPI 0x14u
static int atlas_gp_manager_ready(struct fpga_manager *mgr)
{
    struct atlas_manager_readback a,b;
    return !atlas_target_socfpga_manager_readback(mgr,&a) &&
           !atlas_target_socfpga_manager_readback(mgr,&b) &&
           atlas_manager_first_config_operating(&a,&b);
}
int atlas_target_gp_read_gpo(struct fpga_manager *mgr,u32 *value)
{
    if (!value || !atlas_gp_manager_ready(mgr)) return -EPERM;
    *value=socfpga_fpga_readl(mgr->priv,ATLAS_FPGAMGR_GPO);
    return atlas_gp_manager_ready(mgr)?0:-EIO;
}
int atlas_target_gp_read_gpi(struct fpga_manager *mgr,u32 *value)
{
    if (!value || !atlas_gp_manager_ready(mgr)) return -EPERM;
    *value=socfpga_fpga_readl(mgr->priv,ATLAS_FPGAMGR_GPI);
    return atlas_gp_manager_ready(mgr)?0:-EIO;
}
int atlas_target_gp_write_gpo(struct fpga_manager *mgr,u32 value)
{
    u32 previous,after;
    if (value>1u || atlas_target_gp_read_gpo(mgr,&previous) || previous>1u ||
        value==(previous&1u) || !atlas_gp_manager_ready(mgr)) return -EPERM;
    socfpga_fpga_writel(mgr->priv,ATLAS_FPGAMGR_GPO,value);
    if (atlas_target_gp_read_gpo(mgr,&after) || after!=value) return -EIO;
    return 0;
}
#endif

'''
def make_patch(raw):
    if hashlib.sha256(raw).hexdigest()!=OLD_PIN or raw.count(ANCHOR)!=1: raise ValueError('wrong pinned configuration-poll manager')
    return raw.replace(ANCHOR,HELPER+ANCHOR,1)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('new_output',type=Path);a=p.parse_args();
    if not a.input.is_file() or a.input.is_symlink() or a.new_output.exists() or a.new_output.is_symlink():raise ValueError('refuse nonregular/overwrite')
    b=make_patch(a.input.read_bytes());a.new_output.write_bytes(b);print(hashlib.sha256(b).hexdigest())
